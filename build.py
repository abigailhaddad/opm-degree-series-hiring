"""Hires into OPM degree-required occupational series, by year, from EHRI.

Series list: OPM qualification standards crosswalk (copied from ../opm-educ-req,
tier == 'mandatory'). Hires: impactproject/opm-ehri-data accessions on Hugging Face.
"""
import json, re
import duckdb, pandas as pd
from huggingface_hub import HfApi, hf_hub_download

REPO = "impactproject/opm-ehri-data"
YEARS = [2024, 2025, 2026]
FIRST = "202401"


def series_table():
    tiers = pd.DataFrame(json.load(open("opm_series_tiers.json")))
    sub = json.load(open("mandatory_subcategory.json"))
    prof = set(sub["professional"]["series"])
    tiers["series_num"] = tiers.series_num.astype(str).str.zfill(4)
    assert tiers.series_num.is_unique
    m = tiers[tiers.tier == "mandatory"].copy()
    m["mandatory_type"] = m.series_num.map(lambda s: "professional" if s in prof else "qualification")
    ev = pd.read_csv("opm_degree_series_evidence.csv", dtype=str)[["series_num", "requirement_kind", "text_mentions_experience_alone"]]
    m = m.merge(ev, on="series_num", how="left")
    ex = json.load(open("not_education_required.json")); ex.pop("_comment")
    assert set(ex) <= set(m.series_num), "excluded series not in the mandatory tier"
    m = m[~m.series_num.isin(ex)]
    add = json.load(open("added_series.json")); add.pop("_comment")
    extra = pd.DataFrame([{"series_num": s, "series_title": a["title"], "tier": "mandatory", "mandatory_type": "qualification",
                           "requirement_kind": "degree", "text_mentions_experience_alone": "False"} for s, a in add.items()])
    m = pd.concat([m, extra], ignore_index=True).sort_values("series_num").reset_index(drop=True)
    assert m.requirement_kind.notna().all()
    m.loc[m.requirement_kind == "student enrollment", "mandatory_type"] = ""  # professional/qualification applies to degree series only
    return tiers, m


def latest_files():
    files = [f for f in HfApi().list_repo_files(REPO, repo_type="dataset")
             if re.fullmatch(r"accessions/accessions_\d{6}_v\d+\.parquet", f)]
    best = {}
    for f in files:
        mo, v = re.search(r"_(\d{6})_v(\d+)", f).groups()
        if mo >= FIRST and int(v) > best.get(mo, (0, ""))[0]:
            best[mo] = (int(v), f)
    return {m: f for m, (v, f) in sorted(best.items())}


def load_hires():
    """One row per accession action NEW HIRE* or TRANSFER IN*, all months >= FIRST, newest version of each file."""
    lf = latest_files()
    paths = {m: hf_hub_download(REPO, f, repo_type="dataset") for m, f in lf.items()}
    con = duckdb.connect()
    parts = []
    for m, p in paths.items():
        parts.append(f"""select '{m}' as file_month, '{lf[m]}' as file,
            hash(t) as h, t.occupational_series_code as series, t.occupational_series as series_title,
            left(t.personnel_action_effective_date_yyyymm,4) as eff_year,
            t.personnel_action_effective_date_yyyymm as eff_ym
            from read_parquet('{p}', union_by_name=true) t where t.accession_category like 'NEW HIRE%' or t.accession_category like 'TRANSFER IN%'""")
    con.execute("create table hires as " + " union all ".join(parts))
    return con, lf


def result_table(con, tiers, mand):
    """One row per degree-required series: new hires + transfers in by effective year, and share of all such accessions."""
    yrs = ",".join(f"'{y}'" for y in YEARS)
    cols = ", ".join(f"count(*) filter (where eff_year='{y}')::int as hires_{y}" for y in YEARS)
    a = con.sql(f"select series, any_value(series_title) ehri_title, {cols} from hires where eff_year in ({yrs}) group by series").df()
    out = mand.rename(columns={"series_num": "series", "series_title": "opm_title"})[
        ["series", "opm_title", "requirement_kind", "mandatory_type", "text_mentions_experience_alone"]]
    out = out.merge(a, on="series", how="left")
    num = [f"hires_{y}" for y in YEARS]
    out[num] = out[num].fillna(0).astype(int)
    out["ehri_title"] = out.ehri_title.fillna("(no EHRI hires 2024-26)")
    tot = totals(con)
    for y in YEARS:
        out[f"pct_of_all_{y}"] = (100 * out[f"hires_{y}"] / tot[y]).round(3)
    out["hiring_any_year"] = out[num].sum(axis=1) > 0
    return out.sort_values("series").reset_index(drop=True)


def totals(con):
    """All new hires + transfers in, all series (including trades, redacted/invalid codes), by effective year."""
    d = con.sql("select eff_year, count(*) n from hires where eff_year >= '2024' group by 1").df()
    return {y: int(d[d.eff_year == str(y)].n.iloc[0]) for y in YEARS}


def share_table(con, tiers, res):
    """Denominator = every accession in scope. Rows reconcile to the total."""
    ex = json.load(open("not_education_required.json")); ex.pop("_comment")
    lab = {s: "OPM tier: " + t for s, t in zip(tiers.series_num, tiers.tier)}
    for s in ex: lab[s] = "dropped: OPM allows an experience-only route"
    for s, k in zip(res.series, res.requirement_kind):
        lab[s] = "student-trainee series (enrollment requirement)" if k == "student enrollment" else "education-required series"
    con.register("lab", pd.DataFrame({"series": list(lab), "grp": list(lab.values())}))
    d = con.sql("""select h.eff_year y, coalesce(l.grp, 'series not on OPM GS list (trades/wage grade, other)') grp, count(*) n
        from hires h left join lab l on l.series = h.series where eff_year >= '2024' group by 1, 2""").df()
    p = d.pivot(index="grp", columns="y", values="n").fillna(0).astype(int)
    p.columns = [int(c) for c in p.columns]
    tot = p.sum()
    trainee = res[res.requirement_kind.str.startswith("student enrollment")]
    deg = res[~res.requirement_kind.str.startswith("student enrollment")]
    rows = {
        "TOTAL new hires + transfers in (all series)": tot,
        f"education-required series, excl. student trainee ({len(deg)} series)": pd.Series({y: int(deg[f"hires_{y}"].sum()) for y in YEARS}),
        f"  + student-trainee series ({len(trainee)} series, enrollment requirement)": pd.Series({y: int(trainee[f"hires_{y}"].sum()) for y in YEARS}),
    }
    out = pd.DataFrame(rows).T
    out.loc[f"all {len(res)} education-required series incl. student trainee"] = out.iloc[1] + out.iloc[2]
    pct = (100 * out.div(tot, axis=1)).round(1)
    assert (p.loc["education-required series"] == out.iloc[1]).all(), "by-group table disagrees with series table"
    return out, pct, p


def excluded_table(con, tiers):
    """Series tagged 'mandatory' by the classifier but dropped: OPM's standard has an experience-only route. Quote pulled from OPM text."""
    import requirements as q
    ex = json.load(open("not_education_required.json")); ex.pop("_comment")
    src = pd.read_csv("opm_scraped_requirements_source.csv", dtype=str).fillna("").set_index("series_num")
    cols = ", ".join(f"count(*) filter (where eff_year='{y}')::int as hires_{y}" for y in YEARS)
    hires = con.sql(f"select series, {cols} from hires where eff_year in ({','.join(repr(str(y)) for y in YEARS)}) group by series").df().set_index("series")
    rows = []
    for s, spec in sorted(ex.items()):
        t = q.clean(src.loc[s].requirement_html or src.loc[s].requirement_text); i = t.find(spec["anchor"])
        assert i >= 0, f"anchor not found for {s}"
        rows.append({"series": s, "opm_title": src.loc[s].series_title, "judgment_call": spec["judgment"],
                     "opm_quote": t[i:i + 300], "opm_url": src.loc[s].url,
                     **{f"hires_{y}": int(hires[f"hires_{y}"].get(s, 0)) for y in YEARS}})
    return pd.DataFrame(rows)

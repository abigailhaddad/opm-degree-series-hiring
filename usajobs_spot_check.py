"""Spot check: do recent USAJOBS postings in our series say what OPM's standard says?

Source: abigailhaddad/usajobs-scraping on Hugging Face (announcement text), read server-side with DuckDB range reads
(nothing is downloaded to disk). Months are set below. Only General Schedule pay plans (GS, GM) are compared: VA Title 38
plans (VN, VM, ...) and nonappropriated-fund plans (NF) follow other standards, and OPM's GS standards do not govern them.

Checks, per series:
  states_education   the posting text contains an education/degree statement (keyword match)
  reproduces_opm     the posting shares >= 3 eight-word phrases with OPM's education passage for that series
  exp_only_route     (dropped series only) the posting contains a literal 'OR ... four/five years of ... experience' alternative
These are text matches, not a reading of every posting.
"""
import json, re
import duckdb, pandas as pd
import build, requirements

MONTHS = ["2026_11", "2026_12"]
GS = ["GS", "GM"]
EDU = r"degree|semester hours|bachelor|master|doctor|graduate of|education requirement|accredited|course work|coursework"
ROUTE = re.compile(r"\b(?:OR|or)\b[\s:.\-–]*(?:\(?[A-Za-z]\)\s*|[A-Za-z]\.\s+)?(?:Experience:?\s*)?(?:Four|4|Five|5)[ -]years?\s+(?:\(\d\)\s*)?(?:of\s+)?"
                   r"(?:such\s+|appropriate\s+|general\s+|archeological\s+|scientific,?\s+|professional\s+)?(?:[A-Za-z,/\-]+\s+){0,12}?experience", re.I)


def shingles(t, n=8):
    w = re.findall(r"[a-z0-9']+", t.lower().replace("’", "'"))
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def run():
    tiers, m = build.series_table()
    ex = json.load(open("not_education_required.json")); ex.pop("_comment")
    lst = ",".join(f"'{s}'" for s in sorted(set(m.series_num) | set(ex)))
    frames = []
    for mo in MONTHS:
        u = f"hf://datasets/abigailhaddad/usajobs-scraping/data/{mo}.parquet"
        frames.append(duckdb.sql(f"""select usajobsControlNumber cn, positionTitle title, hiringAgencyName agency, positionOpenDate opened,
            payScale, occupationalSeries series, qualificationSummary qs, education ed, requirements rq
            from read_parquet('{u}') where occupationalSeries in ({lst})""").df())
    d = pd.concat(frames).drop_duplicates("cn")
    d["text"] = (d.qs.fillna("") + " " + d.ed.fillna("") + " " + d.rq.fillna("")).str.replace(r"\s+", " ", regex=True)
    all_posts = len(d); d = d[d.payScale.isin(GS)].copy()
    tr = set(m[m.requirement_kind == "student enrollment"].series_num)
    d["group"] = d.series.map(lambda s: "dropped (experience-only route)" if s in ex else ("student-trainee" if s in tr else "education-required"))
    d["states_education"] = d.text.str.contains(EDU, case=False, regex=True)
    rq = requirements.build().set_index("series"); opm = {s: shingles(rq.loc[s].requirement_passage) for s in rq.index}
    d["reproduces_opm"] = [len(opm.get(s, set()) & shingles(t)) >= 3 if s in opm else None for s, t in zip(d.series, d.text)]
    d["exp_only_route"] = d.text.map(lambda t: bool(ROUTE.search(t)))
    d["url"] = "https://www.usajobs.gov/job/" + d.cn.astype(str)
    by = d.groupby(["group", "series"]).agg(gs_postings=("cn", "count"), pct_states_education=("states_education", "mean"),
         pct_reproduces_opm_wording=("reproduces_opm", lambda x: x.dropna().mean() if x.notna().any() else None),
         pct_with_experience_only_route=("exp_only_route", "mean")).reset_index()
    for c in by.columns:
        if c.startswith("pct"): by[c] = (100 * by[c]).round(1)
    first = lambda t, k: (lambda mm: t[mm.start():mm.start() + k] if mm else t[:k])(re.search(r"(?i)basic requirement|education requirement|degree:|education:", t))
    samp = d.sort_values(["series", "opened"]).groupby("series").head(1).copy()
    samp["posting_education_excerpt"] = [first(t, 450) for t in samp.text]
    samp = samp[["group", "series", "title", "agency", "payScale", "opened", "url", "states_education", "reproduces_opm", "exp_only_route", "posting_education_excerpt"]]
    return d, by, samp, all_posts


if __name__ == "__main__":
    d, by, samp, n_all = run()
    by.to_csv("usajobs_spot_check_by_series.csv", index=False); samp.to_csv("usajobs_spot_check_sample.csv", index=False)
    print(f"{n_all} postings in our series; {len(d)} General Schedule; months {MONTHS}")
    print(d.groupby("group").agg(n=("cn", "count"), states_education=("states_education", "mean"), reproduces=("reproduces_opm", "mean"), exp_only=("exp_only_route", "mean")).round(3))

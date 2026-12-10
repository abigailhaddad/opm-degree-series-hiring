"""Education of possible U.S. Tech Force hires vs other GS-14 2210 new hires, from EHRI accessions.

Fingerprint definitions are copied from the techforce-ehri project's config.yaml (that project documents why):
  candidates: 2210 new hire, GS/GM 13-14, not-to-exceed date 640-800 days after the first of the event month
  core:       2210 new hire, Schedule A (appointment_type_code 40), GS/GM 14 or NH-04, term about two years (640-800 d)
              or about one year (300-430 d)
There is no Tech Force flag in EHRI, so these are people who look like Tech Force hires, not confirmed ones.
"""
import duckdb, pandas as pd
from huggingface_hub import hf_hub_download
import build

FIRST_EVENT = "202507"          # same baseline start as techforce-ehri
DEGREE_CODES = ["13", "14", "15", "16", "17", "18", "19", "20", "21", "22"]  # bachelor's through post-doctorate
GROUPS = ["candidates", "core", "other GS-14 2210 new hires"]


def load():
    lf = {m: f for m, f in build.latest_files().items() if m >= FIRST_EVENT}
    paths = [hf_hub_download(build.REPO, f, repo_type="dataset") for f in lf.values()]
    con = duckdb.connect()
    plist = ",".join(f"'{p}'" for p in paths)
    con.execute(f"""create table it as
      select personnel_action_effective_date_yyyymm eff, appointment_type_code, pay_plan_code, grade, agency, agency_subelement,
             education_level_code, education_level, education_level_bracket,
             date_diff('day', make_date(cast(substr(personnel_action_effective_date_yyyymm,1,4) as int),
                       cast(substr(personnel_action_effective_date_yyyymm,5,2) as int), 1),
                       try_cast(appointment_not_to_exceed_date as date)) dd
      from read_parquet([{plist}], union_by_name=true)
      where accession_category like 'NEW HIRE%' and occupational_series_code='2210'
        and personnel_action_effective_date_yyyymm >= '{FIRST_EVENT}'""")
    con.execute("""create table g as select *,
        coalesce(pay_plan_code in ('GS','GM') and try_cast(grade as int) between 13 and 14 and dd between 640 and 800, false) as cand,
        coalesce(appointment_type_code='40' and ((pay_plan_code in ('GS','GM') and try_cast(grade as int)=14) or (pay_plan_code='NH' and grade='04'))
                 and (dd between 640 and 800 or dd between 300 and 430), false) as core,
        coalesce(pay_plan_code in ('GS','GM') and try_cast(grade as int)=14, false) as gs14
      from it""")
    return con, lf


def membership(con):
    """Long table: one row per person-action per group it belongs to. 'other' = GS-14 2210 not candidate and not core."""
    return con.sql("""
      select 'candidates' grp, * from g where cand
      union all select 'core', * from g where core
      union all select 'other GS-14 2210 new hires', * from g where gs14 and not cand and not core""")


def education_table(con):
    con.register("m", membership(con).df())
    deg = ",".join(f"'{c}'" for c in DEGREE_CODES)
    df = con.sql(f"""select grp, count(*) n,
        count(*) filter (education_level_code in ({deg})) bachelors_or_higher,
        count(*) filter (education_level_code = '12') four_years_college_no_degree_listed,
        count(*) filter (education_level_code in ('17','18','19','20','21','22','15','16')) masters_or_higher,
        count(*) filter (education_level_code is null or education_level_code in ('','*') or education_level='NO DATA REPORTED' or education_level='INVALID') no_data_or_invalid
        from m group by grp""").df().set_index("grp").reindex(GROUPS)
    d = df.drop(columns="n")
    pct = (100 * d.div(df.n, axis=0)).round(1).add_prefix("pct_")
    return pd.concat([df[["n"]], d, pct], axis=1)


def distribution(con):
    con.register("m", membership(con).df())
    d = con.sql("select grp, education_level_bracket b, count(*) n from m group by 1,2").df()
    return d.pivot(index="b", columns="grp", values="n").fillna(0).astype(int).reindex(columns=GROUPS)


def by_agency(con, min_n=8):
    """Bachelor's-or-higher share by agency within each group (agencies with >= min_n in that group)."""
    con.register("m", membership(con).df())
    deg = ",".join(f"'{c}'" for c in DEGREE_CODES)
    return con.sql(f"""select grp, agency, count(*) n,
        count(*) filter (education_level_code in ({deg})) bachelors_or_higher,
        round(100.0*count(*) filter (education_level_code in ({deg}))/count(*),1) pct_bachelors_or_higher,
        count(*) filter (education_level_bracket='HIGH SCHOOL OR LESS') coded_high_school_or_less
        from m group by 1,2 having count(*)>={min_n} order by 1, 3 desc""").df()


def agency_mix(con):
    con.register("m", membership(con).df())
    d = con.sql("select grp, agency, count(*) n from m group by 1,2").df()
    tot = d.groupby("grp").n.sum()
    d["pct_of_group"] = (100 * d.n / d.grp.map(tot)).round(1)
    top = d.sort_values("n", ascending=False).groupby("grp").head(5)
    return top.sort_values(["grp", "n"], ascending=[True, False])


def same_agency(con, min_n=8):
    """Agencies with >= min_n in BOTH candidates and the other-GS-14 group: compares like with like on reporting practice."""
    a = by_agency(con, min_n)
    c = a[a.grp == "candidates"].set_index("agency"); o = a[a.grp == "other GS-14 2210 new hires"].set_index("agency")
    both = c.index.intersection(o.index)
    return pd.DataFrame({"candidates_n": c.loc[both, "n"], "candidates_pct_ba": c.loc[both, "pct_bachelors_or_higher"],
                         "other_n": o.loc[both, "n"], "other_pct_ba": o.loc[both, "pct_bachelors_or_higher"]})


def top_depts(con, k=3):
    """The k departments/agencies with the most candidates."""
    con.register("m", membership(con).df())
    return con.sql(f"select agency from m where grp='candidates' group by 1 order by count(*) desc limit {k}").df().agency.tolist()


def dept_table(con, depts):
    """Per department, per group: n and education shares. Same agency in every row, so reporting practice is held fixed."""
    con.register("m", membership(con).df())
    deg = ",".join(f"'{c}'" for c in DEGREE_CODES)
    names = ",".join(f"'{d}'" for d in depts)
    df = con.sql(f"""select agency department, grp "group", count(*) n,
        count(*) filter (education_level_code in ({deg})) bachelors_or_higher,
        round(100.0*count(*) filter (education_level_code in ({deg}))/count(*),1) pct_bachelors_or_higher,
        count(*) filter (education_level_bracket='HIGH SCHOOL OR LESS') coded_high_school_or_less,
        round(100.0*count(*) filter (education_level_bracket='HIGH SCHOOL OR LESS')/count(*),1) pct_coded_high_school_or_less,
        count(*) filter (education_level_bracket='NO DATA REPORTED') no_data
        from m where agency in ({names}) group by 1,2""").df()
    df["group"] = pd.Categorical(df["group"], GROUPS)
    df["department"] = pd.Categorical(df["department"], depts)
    return df.sort_values(["department", "group"]).reset_index(drop=True)


def treasury_bureaus(con):
    """Within Treasury: sub-element by group, to see whether one bureau drives the pattern."""
    con.register("m", membership(con).df())
    deg = ",".join(f"'{c}'" for c in DEGREE_CODES)
    return con.sql(f"""select agency_subelement bureau, grp "group", count(*) n,
        round(100.0*count(*) filter (education_level_code in ({deg}))/count(*),1) pct_bachelors_or_higher,
        round(100.0*count(*) filter (education_level_bracket='HIGH SCHOOL OR LESS')/count(*),1) pct_coded_high_school_or_less
        from m where agency='DEPARTMENT OF TREASURY' group by 1,2 having count(*)>=3 order by 3 desc""").df()

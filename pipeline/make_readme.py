"""Writes ../README.md. The series table is generated from the data, so rerun this (and make_xlsx.py) after any rebuild."""
import re
import build, requirements

tiers, mand = build.series_table(); con, files = build.load_hires(); res = build.result_table(con, tiers, mand)
reqs = requirements.build().set_index("series")
core = res[~res.requirement_kind.str.startswith("student enrollment")].sort_values("series")
asof = max(files)


def lead(t, n=230):
    t = re.sub(r"^\s*Basic Requirements:?\s*", "", re.sub(r"\s+", " ", t).strip()).replace("|", "/")
    if len(t) <= n: return t
    return t[:n].rsplit(" ", 1)[0] + " …"


rows = []
for r in core.itertuples():
    q = reqs.loc[r.series]
    rows.append(f"| {r.series} | {re.sub(r'^(GS-)?0*\d+\s+', '', q.opm_title).replace('|', '/')} | {lead(q.requirement_passage)} | {r.hires_2024:,} | {r.hires_2025:,} | {r.hires_2026:,} |")
table = "\n".join(["| Series | Title | OPM education requirement (opening words; full text in the xlsx) | 2024 | 2025 | 2026* |", "|---|---|---|--:|--:|--:|"] + rows)

readme = f"""# Hires into OPM education-required occupations

Every General Schedule occupational series where OPM's qualification standard requires education, the requirement in OPM's own words, and how many people were hired into each in 2024, 2025 and 2026.

**The file to share: [`degree_series_hiring.xlsx`](degree_series_hiring.xlsx).** Tabs: share of all hires, hires by series, full requirement text, series left out, and a spot check against recent USAJOBS postings. Everything else is in `pipeline/` (code, inputs, notebook).

## What counts
- **Education-required:** OPM's standard for the series asks for a degree or equivalent coursework, and does not let you qualify on experience alone. Series that do allow experience alone are left out (listed in the xlsx, `dropped_series`).
- **Student-trainee series** (requirement is school enrollment) are not in the table below; they are in the xlsx, marked.
- **Hires:** new hires plus transfers in, from the EHRI accessions data (`impactproject/opm-ehri-data` on Hugging Face), counted by effective year, newest file version per month. Hires in all series, trades included, are the denominator for the share tab.
- \\*2026 is partial: data through the {asof} release.

## Series and hires (counts)
{table}

## Weaknesses
- The newest year is partial and late filings keep arriving, so don't read a year-over-year change off it.
- EHRI has no person id; counts are action rows.
- The education list is automated plus manual overrides and was read series by series for the requirement text only; some series accept a degree or a combination of education and experience. Nursing (0610) accepts a degree, associate degree or diploma.
- OPM's pages block automated fetches, so requirement text is as scraped in April 2026.
- The requirement column above is the first words of OPM's passage, cut for length; use the xlsx for the full text.
- The USAJOBS spot check covers two months and General Schedule postings only, and is a text match.

Method details and how to rebuild: `pipeline/`.
"""
open("../README.md", "w").write(readme)
print(len(core), "series in table; as of", asof)

import nbformat as nbf
nb=nbf.v4.new_notebook(); C=[]
md=lambda s:C.append(nbf.v4.new_markdown_cell(s)); code=lambda s:C.append(nbf.v4.new_code_cell(s))
md("""# Education of possible U.S. Tech Force hires vs other GS-14 2210 new hires

EHRI has no Tech Force flag, so these are **hires who look like Tech Force hires**, not confirmed fellows. The footprint is the one documented in the `techforce-ehri` project (definitions in `techforce.py`):
- **candidates:** series 2210 new hires, GS/GM 13-14, not-to-exceed date about two years after the start;
- **core:** series 2210 new hires, Schedule A, GS-14 or NH-04, one- or two-year term (a narrower tier; it overlaps candidates but is not a subset);
- **other GS-14 2210 new hires:** GS/GM-14 series 2210 new hires matching neither tier. This is the comparison group.

All three use new hires only (transfers in excluded), event months 2025-07 onward. "Bachelor's or higher" = EHRI `education_level_code` 13-22.

**Read the caveat before the numbers:** EHRI education is recorded very differently by agency, so these percentages are not a reliable measure of who holds a degree.""")
code("import techforce as t, pandas as pd\ncon, files = t.load()\nprint(len(files), 'monthly files,', min(files), 'to', max(files))")
md("## Share with a bachelor's degree or higher, as coded in EHRI")
code("edu = t.education_table(con); edu.T")
md("## Education coding by group (EHRI bracket)")
code("t.distribution(con)")
md("## Why the headline gap can't be trusted: agency mix and agency-specific coding")
code("display(t.agency_mix(con))\nt.by_agency(con)")
md("## Same agency, both groups (agencies with at least 8 in each)")
code("t.same_agency(con)")
md("## Top three departments by candidates, each on its own\nWithin one department the agency's coding practice is held fixed. Treasury is split by bureau because one bureau supplies most of its candidates.")
code("depts = t.top_depts(con, 3)\ndisplay(t.dept_table(con, depts))\nt.treasury_bureaus(con)")
md("""## What this does and doesn't show
- **Agency mix differs sharply.** Candidates are mostly Treasury; the comparison group is spread across other agencies. A raw gap between groups mixes program differences with agency reporting differences.
- **EHRI education is coded inconsistently by agency.** Some agencies show almost no one above high school for roles that routinely need a degree (see the agency table). Treat any share here as a lower bound at best, and not as the share who actually hold degrees.
- **Candidates are a footprint, not a roster.** Other agencies can make two-year GS-14 IT hires that look identical; some real fellows may not match. The `techforce-ehri` README lists these weaknesses.
- **Small cells.** Same-agency rows rest on small counts.
- **The newest months are incomplete** (late filings, and OPM's appointment-type field shows INVALID for many recent records, which can drop Schedule A hires from the core tier).
- For degree status of confirmed fellows, a roster with a different source (e.g. the LinkedIn work in `techforce-people`) would be needed; it is a small, self-selected sample.""")
nb.cells=C; nbf.write(nb,'techforce_education.ipynb')

import nbformat as nbf
nb=nbf.v4.new_notebook(); C=[]
md=lambda s:C.append(nbf.v4.new_markdown_cell(s)); code=lambda s:C.append(nbf.v4.new_code_cell(s))
md("""# Hires into OPM education-required occupations, 2024-2026

**Series list:** GS series whose OPM qualification standard sets an education requirement (`tier == 'mandatory'` in `opm_series_tiers.json`, from the sibling `opm-educ-req` project), minus series where OPM's standard also lets you qualify on experience alone (`not_education_required.json`). That tier is broader than "degree required": the student-trainee series require current school enrollment, nursing (0610) accepts a degree, associate degree or diploma, and most of the rest ("degree") accept a degree *or* a combination of education and experience. `requirement_kind` separates these, and `opm_degree_series_evidence.csv` has OPM's text for each series. "Optional" series, where experience alone also qualifies, are not in the list.

**Hires:** `impactproject/opm-ehri-data` accessions on Hugging Face: rows whose `accession_category` starts with `NEW HIRE` or `TRANSFER IN`, counted by `personnel_action_effective_date_yyyymm` year. The newest file version of each month is used, from 2024-01 on, so late-filed actions effective in 2024-26 are included. EHRI is taken as the source.""")
code("from build import *\nimport pandas as pd\ntiers, mand = series_table()\ncon, files = load_hires()\nres = result_table(con, tiers, mand)\nprint(len(files), 'monthly files,', min(files), 'to', max(files))")
md("## Share of all hires that went into education-required series\nDenominator: every new hire and transfer in, all series, including trades, other series not on OPM's GS list, and rows with a blank or invalid series code.")
code("counts, pct, by_tier = share_table(con, tiers, res)\ndisplay(counts)\ndisplay(pct.add_suffix(' (%)'))\nby_tier")
md("## The tab: every education-required series")
code("res.drop(columns=['hiring_any_year']).style.hide(axis='index')")
md("## Series dropped because OPM lets you qualify on experience alone\nThe classifier tagged these 'mandatory', but OPM's standard offers a route that needs no education, so they are not education-required and are excluded from everything above. Quote pulled from OPM's text. Two independent scans (a text pattern and OPM's HTML 'OR' markers) found these; 0807 is a judgment call (OPM text lets experience substitute for education and says some qualify on experience alone).")
code("excluded_table(con, tiers)")
md("## Specific degree / coursework requirement for each series\nOPM's own wording, extracted verbatim by `requirements.py` from the scraped qualification standards (no paraphrasing), from the start of the basic requirements to the first experience heading or the end of the page. Where the text is a hand decision (see `manual_cuts.json`), `cut_method` says `manual` and the reason is recorded there. `hours_mentioned`, license, accredited and combination columns are text matches on that passage. The student-trainee series all share one OPM standard.")
code("import requirements\nreqs = requirements.build()\nreqs[['series','opm_title','requirement_kind','hours_mentioned','requirement_passage','note','passage_contains_experience_text','passage_ends_at','opm_url']]")
md("## Table for the README (image)\nEvery education-required series (student-trainee series excluded), OPM's requirement in its own words (opening words), and hire counts. Written to `../images/` and embedded in the README, so the README itself holds no numbers.")
code("import os, requirements, render_table\nos.makedirs('../images', exist_ok=True)\nreqs_ix = requirements.build().set_index('series')\npaths = render_table.make_pngs(res, reqs_ix, max(files))\nfrom IPython.display import Image, display\nfor p in paths: display(Image(p))")
md("## Downloadable tables\nThe main table is written to `../degree_series_hiring.csv`: every education-required series (student-trainee series included, marked in `requirement_kind`) with hires by year, the total, and OPM's full requirement text, sorted by total. Supporting tables go to this folder.")
code("""import usajobs_spot_check as uc
reqs_full = requirements.build()
main = res.merge(reqs_full[['series','requirement_passage','note','opm_url']], on='series', how='left')
main['total_hires_2024_26'] = main.hires_2024 + main.hires_2025 + main.hires_2026
main = main.sort_values(['total_hires_2024_26','series'], ascending=[False, True])
main = main[['series','opm_title','requirement_kind','hires_2024','hires_2025','hires_2026','total_hires_2024_26','requirement_passage','note','opm_url']].rename(columns={'requirement_passage':'opm_education_requirement'})
main.to_csv('../degree_series_hiring.csv', index=False)
counts.reset_index().rename(columns={'index':'group'}).join(pct.add_suffix(' (%)').reset_index(drop=True)).to_csv('share_of_all_hires.csv', index=False)
excluded_table(con, tiers).to_csv('dropped_series.csv', index=False)
d, by, samp, n_all = uc.run()
by.merge(samp[['series','title','agency','opened','url','posting_education_excerpt']], on='series', how='left').to_csv('usajobs_spot_check.csv', index=False)
print(len(main), 'series in the main table;', len(d), 'General Schedule postings in the spot check')""")
md("## Series actually hiring")
code("""num=[f'hires_{y}' for y in YEARS]
core=res[~res.requirement_kind.str.startswith('student enrollment')]
print('education-required series:', len(res), '| with >=1 hire in 2024-26:', int(res.hiring_any_year.sum()))
for y in YEARS: print(y, 'series with >=1 hire:', int((res[f'hires_{y}']>0).sum()))
core.assign(total=core[num].sum(axis=1)).sort_values('total', ascending=False).head(10)[['series','ehri_title']+num+['total']]""")
md("""## What these numbers cover and don't
- **2026 is partial:** files run through the 2026-10 release; later months and late filings are not in. 2025 will also grow as late filings arrive. Don't read a year-over-year change off the newest year.
- **Version choice:** monthly files are replaced by newer versions, which can be smaller as OPM drops or corrects rows. The newest version of each month is used.
- **Counted:** new hires (competitive, excepted, SES) plus transfers in (individual and mass). Other accession types do not appear in the data.
- **Series codes** are joined on the 4-digit code. Hires in series not on OPM's GS list (wage-grade trades, 0456 Wildland Fire Management, blank/invalid codes) are in the denominator but not the numerator.
- The education-required classification comes from `opm-educ-req`: automated over OPM's text plus manual overrides, not re-verified series by series here. 1102 Contracting is a judgment call (the OPM text mentions an experience route at some grades).
- OPM's live pages were not re-checked; the requirement text is as scraped.""")
nb.cells=C; nbf.write(nb,'degree_series_hiring.ipynb')

# Hires into OPM education-required occupations

Lists every GS series where OPM's qualification standard requires education (series where OPM also lets you qualify on experience alone are excluded, see `not_education_required.json`), counts new hires plus transfers in to each by year from the EHRI accessions mirror on Hugging Face (`impactproject/opm-ehri-data`), and gives their share of all such hires, trades and other series included in the denominator.

`tables.html` has every table with sortable columns (open it in a browser).

Run `degree_series_hiring.ipynb` (uses `build.py`; `make_nb.py` regenerates the notebook). Outputs: `degree_series_hires_by_year.csv` / `.xlsx` (series table, plus a share tab in the xlsx), `share_of_all_hires.csv`. `opm_degree_series_evidence.csv` holds a short OPM excerpt per series.

`degree_series_requirements.csv` (and the `requirements_text` tab in the xlsx) gives each series' specific degree / coursework requirement in OPM's own wording, extracted by `requirements.py` from `opm_scraped_requirements_source.csv` (the scraped OPM standards). `proof_requirement_passages_sample.csv` shows a sample of passages against what follows them in the source.

## Method
- Series list: `opm_series_tiers.json` (copied from the `opm-educ-req` project), tier `mandatory`, minus series whose OPM standard has an experience-only route (`not_education_required.json`, found by two independent scans of the full OPM text and then read; the quote is pulled from OPM's text by code). `excluded_experience_only_series.csv` lists them. `added_series.json` adds the one series (0414 Entomology) whose standard OPM publishes inside another series' page and so has no row in the classifier's list. `requirement_kind` separates student-trainee series (enrollment), nursing (degree, associate or diploma) and the rest.
- Hires: accessions whose category starts `NEW HIRE` or `TRANSFER IN`, newest file version per month from 2024-01, counted by effective-date year.
- Share: education-required hires over all such accessions in the year, all series.

## Requirement text
Passages show the education requirement in OPM's own wording, not a summary. Kept: the degree, coursework and hours, accreditation, licensure alternatives, and education-and-experience combination routes. Dropped: specialized/general experience sections, grade-by-grade experience ladders, grade-advancement credit rules, exceptions and waivers, and OPM policy commentary.

How the cut is made, in order: (1) from the first Basic Requirements / Education / Degree heading to the first experience-type heading; (2) a narrow text cut at 'Evaluation of Experience' / 'Specialized Experience:' where that subsection sits below heading level; (3) hand decisions, made by reading every distinct passage, for series where those rules left experience, pilot-duty, grandfathering or other non-education text in (and for OPM's engineering group text), recorded with a reason in `manual_cuts.json` and applied by code. A marker that can't be found stops the build. `cut_method` says which applied. `note` records series where OPM also names a credential-only route (a certificate, license or registration, with no college education stated). `passage_contains_experience_text` marks any passage that still mentions experience (for example a table that pairs education with experience by grade). A check confirms that no semester or quarter hours on a series' page fall outside its passage, except the engineering 160-hour program credit rule, which is a grade-credit provision and was dropped on purpose. The student-trainee series share one OPM standard.

## USAJOBS spot check
`usajobs_spot_check.py` compares recent USAJOBS postings in these series with OPM's standard. It reads the announcement text from the `abigailhaddad/usajobs-scraping` Hugging Face dataset server-side with DuckDB (nothing is stored locally; months are set at the top of the script) and keeps General Schedule pay plans (GS, GM) only, because VA Title 38 and nonappropriated-fund plans follow other standards. Per series it reports how many postings state an education requirement, how many reproduce OPM's own wording (shared eight-word phrases with the OPM passage), and, for the dropped series, how many offer a literal 'OR four years of experience' route. Outputs: `usajobs_spot_check_by_series.csv`, and `usajobs_spot_check_sample.csv` (one posting per series, with its USAJOBS link and the education excerpt). These are text matches, not a reading of every posting.

## Weaknesses
- The newest year is partial and late filings keep arriving; no year-over-year change should be read off it.
- Newer file versions can drop rows; only the newest version of each month is used.
- EHRI has no person id; counts are action rows.
- The education classification is automated plus manual overrides and has not been re-verified series by series; some series accept a degree or a combination of education and experience.
- Series outside OPM's GS list (wage-grade trades, blank or invalid codes) are in the denominator only.
- OPM's pages block automated fetches, so requirement text is as scraped, not re-checked live.
- The USAJOBS spot check covers only the months set in the script; postings often use an agency's own wording (VA especially), so a posting that does not reproduce OPM's text can still state the same requirement.

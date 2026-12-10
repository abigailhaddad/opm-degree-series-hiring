# Hires into OPM education-required occupations

Lists every GS series where OPM's qualification standard sets an education requirement, counts new hires plus transfers in to each by year from the EHRI accessions mirror on Hugging Face (`impactproject/opm-ehri-data`), and gives their share of all such hires, trades and other series included in the denominator.

`tables.html` has every table with sortable columns (open it in a browser).

Run `degree_series_hiring.ipynb` (uses `build.py`; `make_nb.py` regenerates the notebook). Outputs: `degree_series_hires_by_year.csv` / `.xlsx` (series table, plus a share tab in the xlsx), `share_of_all_hires.csv`. `opm_degree_series_evidence.csv` holds OPM's requirement text per series.

## Method
- Series list: `opm_series_tiers.json` (copied from the `opm-educ-req` project), tier `mandatory`. `requirement_kind` separates student-trainee series (enrollment), nursing (degree, associate or diploma) and the rest.
- Hires: accessions whose category starts `NEW HIRE` or `TRANSFER IN`, newest file version per month from 2024-01, counted by effective-date year.
- Share: education-required hires over all such accessions in the year, all series.

## Weaknesses
- The newest year is partial and late filings keep arriving; no year-over-year change should be read off it.
- Newer file versions can drop rows; only the newest version of each month is used.
- EHRI has no person id; counts are action rows.
- The education classification is automated plus manual overrides and has not been re-verified series by series; some series accept a degree or a combination of education and experience.
- Series outside OPM's GS list (wage-grade trades, blank or invalid codes) are in the denominator only.
- OPM's pages block automated fetches, so requirement text is as scraped, not re-checked live.

## Tech Force comparison
`techforce_education.ipynb` (uses `techforce.py`) compares the education field for hires who look like U.S. Tech Force hires against other GS-14 series 2210 new hires. EHRI has no program flag, so the footprint (2210, GS-13/14, roughly two-year term; plus a narrower Schedule A tier) is borrowed from the `techforce-ehri` project and is an inference, not a roster. Outputs: `techforce_education_by_group.csv`, `techforce_education_by_agency.csv`, `techforce_education_top_departments.csv` (the three departments with the most candidates, each on its own), `techforce_education_treasury_bureaus.csv`, and tabs in the xlsx.

Weaknesses specific to this part: EHRI education is coded very differently by agency, the groups have very different agency mixes, and the newest months are incomplete. Read the shares as lower bounds at best.

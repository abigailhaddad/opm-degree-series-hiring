# Hires into OPM education-required occupations

Lists every GS series where OPM's qualification standard sets an education requirement, counts new hires plus transfers in to each by year from the EHRI accessions mirror on Hugging Face (`impactproject/opm-ehri-data`), and gives their share of all such hires, trades and other series included in the denominator.

`tables.html` has every table with sortable columns (open it in a browser).

Run `degree_series_hiring.ipynb` (uses `build.py`; `make_nb.py` regenerates the notebook). Outputs: `degree_series_hires_by_year.csv` / `.xlsx` (series table, plus a share tab in the xlsx), `share_of_all_hires.csv`. `opm_degree_series_evidence.csv` holds a short OPM excerpt per series.

`degree_series_requirements.csv` (and the `requirements_text` tab in the xlsx) gives each series' specific degree / coursework requirement in OPM's own wording, extracted by `requirements.py` from `opm_scraped_requirements_source.csv` (the scraped OPM standards). `proof_requirement_passages_sample.csv` shows a sample of passages against what follows them in the source.

## Method
- Series list: `opm_series_tiers.json` (copied from the `opm-educ-req` project), tier `mandatory`. `requirement_kind` separates student-trainee series (enrollment), nursing (degree, associate or diploma) and the rest.
- Hires: accessions whose category starts `NEW HIRE` or `TRANSFER IN`, newest file version per month from 2024-01, counted by effective-date year.
- Share: education-required hires over all such accessions in the year, all series.

## Requirement text
Passages are verbatim, not summarized: from the first Basic Requirements / Education / Degree heading to the first experience-type heading; where an experience subsection sits below heading level, a narrow text cut ('Evaluation of Experience', 'Specialized Experience:') trims it, and `cut_method` records which rule ended each passage. A passage with no cut runs to the end of the page, and `passage_contains_experience_text` marks any that still hold an experience marker (tables pairing education with experience by grade are deliberately kept). Engineering series keep OPM's whole GS-0800 text because its education provisions continue past the first block. The student-trainee series all share one OPM standard. Hours, license, accredited and combination columns are text matches, not interpretation. A check confirms that no semester or quarter hours mentioned on a series' page fall outside its passage.

## Weaknesses
- The newest year is partial and late filings keep arriving; no year-over-year change should be read off it.
- Newer file versions can drop rows; only the newest version of each month is used.
- EHRI has no person id; counts are action rows.
- The education classification is automated plus manual overrides and has not been re-verified series by series; some series accept a degree or a combination of education and experience.
- Series outside OPM's GS list (wage-grade trades, blank or invalid codes) are in the denominator only.
- OPM's pages block automated fetches, so requirement text is as scraped, not re-checked live.


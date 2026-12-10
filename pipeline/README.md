# Pipeline

Run from this folder with plain `python3`.

- `build.py`: series list, EHRI hires (read from Hugging Face), share table.
- `requirements.py`: OPM education passage per series, from `opm_scraped_requirements_source.csv`; hand cuts in `manual_cuts.json`; `not_education_required.json` lists series left out; `added_series.json` adds 0414.
- `usajobs_spot_check.py`: compares recent USAJOBS postings (Hugging Face `abigailhaddad/usajobs-scraping`) with OPM's text.
- `make_xlsx.py` writes `../degree_series_hiring.xlsx`; `make_readme.py` writes `../README.md`; `make_nb.py` writes `degree_series_hiring.ipynb`.
- `proof_requirement_passages_sample.csv`: passages next to what follows them in the source.
- Inputs copied from the `opm-educ-req` project: `opm_series_tiers.json`, `mandatory_subcategory.json`, `manual_overrides.json`, `opm_degree_series_evidence.csv`.

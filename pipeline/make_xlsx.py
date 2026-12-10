"""Builds ../degree_series_hiring.xlsx, the one file to share. Run from this folder: python3 make_xlsx.py"""
import pandas as pd
import build, requirements, usajobs_spot_check as uc

tiers, mand = build.series_table(); con, files = build.load_hires(); res = build.result_table(con, tiers, mand)
counts, pct, _ = build.share_table(con, tiers, res)
share = counts.copy(); share.columns = [f"hires {c}" for c in share.columns]
for c in pct.columns: share[f"% of all hires {c}"] = pct[c]
share = share.reset_index().rename(columns={"index": "group"})
series = res.drop(columns=["hiring_any_year"]).rename(columns=lambda c: c.replace("pct_of_all_", "% of all hires ").replace("_", " "))
series.insert(series.columns.get_loc("hires 2026") + 1, "total hires 2024-26", series["hires 2024"] + series["hires 2025"] + series["hires 2026"])
series = series.sort_values(["total hires 2024-26", "series"], ascending=[False, True])
dropped = build.excluded_table(con, tiers)
reqs = requirements.build()[["series", "opm_title", "requirement_kind", "requirement_passage", "note", "hours_mentioned", "text_has_combination_of_education_and_experience",
                             "text_mentions_license_or_registration", "text_mentions_accredited", "passage_contains_experience_text", "opm_url"]]
d, by, samp, n_all = uc.run()
check = by.merge(samp[["series", "title", "agency", "opened", "url", "posting_education_excerpt"]], on="series", how="left")
check = check.rename(columns={"title": "example_posting_title", "agency": "example_posting_agency", "opened": "example_posting_opened", "url": "example_posting_link"})

about = pd.DataFrame({"": [
    "Hires into OPM education-required occupations (GS series), 2024-2026. Method and caveats: README in the repository.",
    "share_of_all_hires: education-required hires as a share of ALL new hires + transfers in (every series, trades included).",
    "series_hires: every education-required series with EHRI hires by effective year (2026 is partial; late filings keep arriving).",
    "requirements: each series' education requirement in OPM's own wording, from OPM's qualification standards as scraped in April 2026.",
    "dropped_series: series left out because OPM's standard also lets you qualify on experience alone (quote from OPM's text).",
    f"usajobs_check: recent USAJOBS postings (General Schedule, months {', '.join(uc.MONTHS)}) compared with OPM's standard; text matches only.",
    "Every column has a filter button: click it to sort.",
]})

sheets = [("About", about), ("share_of_all_hires", share), ("series_hires", series), ("requirements", reqs), ("dropped_series", dropped), ("usajobs_check", check)]
with pd.ExcelWriter("../degree_series_hiring.xlsx", engine="openpyxl") as w:
    for name, df in sheets:
        df.to_excel(w, sheet_name=name, index=False)
        ws = w.sheets[name]
        if name == "About":
            ws.column_dimensions["A"].width = 150; continue
        ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
        for i, c in enumerate(df.columns, 1):
            letter = ws.cell(1, i).column_letter
            longest = df[c].astype(str).str.len().quantile(0.9) if len(df) else 10
            ws.column_dimensions[letter].width = min(max(len(str(c)) + 2, longest + 2), 60)
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                if isinstance(cell.value, str) and len(cell.value) > 150: cell.alignment = cell.alignment.copy(wrap_text=True, vertical="top")
                if isinstance(cell.value, int) and not isinstance(cell.value, bool): cell.number_format = "#,##0"
        for i, c in enumerate(df.columns, 1):
            if str(c).startswith("%") or str(c).startswith("pct"):
                for r in range(2, ws.max_row + 1): ws.cell(r, i).number_format = "0.0"
print({n: df.shape for n, df in sheets})

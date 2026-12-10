"""Writes tables.html: sortable, formatted tables (DataTables from CDN). Run after the notebooks' outputs exist."""
import json, pandas as pd, build, requirements

tiers, mand = build.series_table(); con, _ = build.load_hires(); res = build.result_table(con, tiers, mand)
counts, pct, _ = build.share_table(con, tiers, res)
share = counts.copy(); share.columns = [f"hires {c}" for c in share.columns]
for c in pct.columns: share[f"% of all {c}"] = pct[c]
share = share.reset_index().rename(columns={"index": "group"})


def spec(df, title, note, pct_cols=(), text_cols=()):
    cols = []
    for c in df.columns:
        d = {"title": c.replace("pct_of_all_", "% of all hires ").replace("pct_", "% ").replace("_", " ")}
        if not pd.api.types.is_numeric_dtype(df[c]) or df[c].dtype == bool: d["type"] = "string"
        elif "pct" in c or c.startswith("%"): d.update(type="num", fmt="pct3" if "of_all" in c and c.startswith("pct") else "pct")
        else: d.update(type="num", fmt="int")
        if c == "requirement_passage": d["wrap"] = True
        cols.append(d)
    data = json.loads(df.astype(object).where(df.notna(), None).to_json(orient="values"))
    return {"title": title, "note": note, "cols": cols, "data": data}

excl = build.excluded_table(con, tiers)
reqs = requirements.build()
reqs = reqs[["series", "opm_title", "requirement_kind", "hours_mentioned", "text_has_combination_of_education_and_experience", "text_mentions_license_or_registration", "text_mentions_accredited", "requirement_passage", "note", "passage_contains_experience_text", "passage_ends_at", "opm_url"]]
tables = [
 spec(share, "Share of all new hires + transfers in that went into education-required series", "Denominator = every accession in scope, all series. Student-trainee series are shown separately; their requirement is school enrollment."),
 spec(reqs, "Specific degree / coursework requirement for each series (OPM's wording)", "Verbatim from OPM's qualification standard, from the start of the basic requirements to the first experience heading or experience subsection (or the end of the page). 'passage contains experience text' marks passages where a Specialized/General/Additional Experience or Quality Ranking marker is still inside. Click a passage to expand. Hours, license, accredited and combination columns are text matches on that passage."),
 spec(excl, "Dropped: OPM lets you qualify on experience alone, so these are not education-required", "The classifier tagged these mandatory, but OPM's standard offers an experience-only route (quote from OPM's text). 0807 is a judgment call. Hires shown for reference; they are excluded from every other table."),
 spec(res.drop(columns=["hiring_any_year"]), "Every education-required series: hires by effective year", "Percent columns are % of all new hires + transfers in that year. 2026 is partial (through the October 2026 release)."),
]
html = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>OPM education-required hires</title>
<link rel="stylesheet" href="https://cdn.datatables.net/1.13.8/css/jquery.dataTables.min.css">
<style>body{font-family:system-ui,sans-serif;margin:24px;max-width:1300px}h2{margin-top:36px}.note{color:#555;margin:4px 0 10px}td.num{text-align:right}td.wrap{white-space:normal;min-width:520px;max-width:760px;font-size:12px}details summary{cursor:pointer}</style></head><body>
<h1>Hires into OPM education-required occupations</h1><p class="note">Click any column header to sort; shift-click to sort by several. Source: OPM EHRI accessions (impactproject/opm-ehri-data).</p>
<div id="root"></div>
<script src="https://code.jquery.com/jquery-3.7.1.min.js"></script>
<script src="https://cdn.datatables.net/1.13.8/js/jquery.dataTables.min.js"></script>
<script>
var TABLES = __DATA__;
var fmt = {int: $.fn.dataTable.render.number(',', '.', 0), pct: $.fn.dataTable.render.number(',', '.', 1, '', '%'), pct3: $.fn.dataTable.render.number(',', '.', 3, '', '%')};
TABLES.forEach(function (t, i) {
  $('#root').append('<h2>' + t.title + '</h2><p class="note">' + t.note + '</p><table id="t' + i + '" class="display compact" width="100%"></table>');
  $('#t' + i).DataTable({
    data: t.data, pageLength: 25, order: [],
    columns: t.cols.map(function (c) { if (c.type === 'num') return {title: c.title, className: 'num', render: fmt[c.fmt]}; if (c.wrap) return {title: c.title, className: 'wrap', render: function (d, type) { if (type !== 'display') return d; var s = $('<div>').text(d).html(); return '<details><summary>' + $('<div>').text(d.slice(0, 220)).html() + '&hellip;</summary>' + s + '</details>'; }}; return {title: c.title}; })
  });
});
</script></body></html>"""
open("tables.html", "w").write(html.replace("__DATA__", json.dumps(tables)))
print("ok", [len(x["data"]) for x in tables])

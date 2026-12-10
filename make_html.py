"""Writes tables.html: sortable, formatted tables (DataTables from CDN). Run after the notebooks' outputs exist."""
import json, pandas as pd, build, techforce as t

tiers, mand = build.series_table(); con, _ = build.load_hires(); res = build.result_table(con, tiers, mand)
counts, pct, _ = build.share_table(con, tiers, res)
share = counts.copy(); share.columns = [f"hires {c}" for c in share.columns]
for c in pct.columns: share[f"% of all {c}"] = pct[c]
share = share.reset_index().rename(columns={"index": "group"})

tcon, _ = t.load()
edu = t.education_table(tcon).reset_index().rename(columns={"grp": "group"})
agency = t.by_agency(tcon)
depts = t.top_depts(tcon, 3); dept = t.dept_table(tcon, depts); bur = t.treasury_bureaus(tcon)
dept["department"] = dept["department"].astype(str); dept["group"] = dept["group"].astype(str)

def spec(df, title, note, pct_cols=(), text_cols=()):
    cols = []
    for c in df.columns:
        d = {"title": c.replace("pct_of_all_", "% of all hires ").replace("pct_", "% ").replace("_", " ")}
        if not pd.api.types.is_numeric_dtype(df[c]) or df[c].dtype == bool: d["type"] = "string"
        elif "pct" in c or c.startswith("%"): d.update(type="num", fmt="pct3" if "of_all" in c and c.startswith("pct") else "pct")
        else: d.update(type="num", fmt="int")
        cols.append(d)
    data = json.loads(df.astype(object).where(df.notna(), None).to_json(orient="values"))
    return {"title": title, "note": note, "cols": cols, "data": data}

tables = [
 spec(share, "Share of all new hires + transfers in that went into education-required series", "Denominator = every accession in scope, all series. Student-trainee series are shown separately; their requirement is school enrollment."),
 spec(res.drop(columns=["hiring_any_year"]), "Every education-required series: hires by effective year", "Percent columns are % of all new hires + transfers in that year. 2026 is partial (through the October 2026 release)."),
 spec(dept, "Top three departments by candidates: education by department and group", "Each department on its own, so agency coding is held fixed. Comparison-group counts are small (Treasury n=9)."),
 spec(bur, "Treasury by bureau (groups with at least 3)", "Within Treasury, coding differs sharply by bureau."),
 spec(edu, "Possible Tech Force hires vs other GS-14 2210 new hires: education as coded in EHRI", "Footprint, not a roster. EHRI education is coded very differently by agency; treat as a lower bound, not a degree rate."),
 spec(agency, "Same measure by agency (agencies with at least 8 in the group)", "Agency coding differences drive much of the raw gap."),
]
html = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>OPM education-required hires</title>
<link rel="stylesheet" href="https://cdn.datatables.net/1.13.8/css/jquery.dataTables.min.css">
<style>body{font-family:system-ui,sans-serif;margin:24px;max-width:1300px}h2{margin-top:36px}.note{color:#555;margin:4px 0 10px}td.num{text-align:right}</style></head><body>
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
    columns: t.cols.map(function (c) { return c.type === 'num' ? {title: c.title, className: 'num', render: fmt[c.fmt]} : {title: c.title}; })
  });
});
</script></body></html>"""
open("tables.html", "w").write(html.replace("__DATA__", json.dumps(tables)))
print("ok", [len(x["data"]) for x in tables])

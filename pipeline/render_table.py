"""Renders the series / requirement / hires table to PNG pages (called from the notebook). Nothing in the README is typed by hand."""
import re, textwrap
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLS = [("Series", 0.000, "l"), ("Title", 0.045, "l"), ("OPM education requirement (opening words; full text in the xlsx)", 0.235, "l"), ("2024", 0.885, "r"), ("2025", 0.923, "r"), ("2026*", 0.961, "r"), ("Total", 1.0, "r")]
WRAP_TITLE, WRAP_REQ, LINES_PER_PAGE = 30, 108, 120


def lead(t, n=300):
    t = re.sub(r"^\s*Basic Requirements:\s*", "", re.sub(r"\s+", " ", t).strip())
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " …"


def make_pngs(res, reqs, asof, outdir="../images", per_page=LINES_PER_PAGE):
    core = res[~res.requirement_kind.str.startswith("student enrollment")].copy()
    core["total"] = core.hires_2024 + core.hires_2025 + core.hires_2026
    core = core.sort_values(["total", "series"], ascending=[False, True])
    rows = []
    for r in core.itertuples():
        q = reqs.loc[r.series]
        title = re.sub(r"(\s+Series)?(,?\s*\d{4})?$", "", re.sub(r"^(GS-)?0*\d+\s*[–-]?\s*", "", q.opm_title))
        rows.append((r.series, textwrap.wrap(title, WRAP_TITLE), textwrap.wrap(lead(q.requirement_passage), WRAP_REQ), f"{r.hires_2024:,}", f"{r.hires_2025:,}", f"{r.hires_2026:,}", f"{r.total:,}"))
    pages, cur, n = [], [], 0
    for row in rows:
        h = max(len(row[1]), len(row[2]), 1)
        if cur and n + h > per_page: pages.append(cur); cur, n = [], 0
        cur.append(row); n += h
    pages.append(cur)
    paths = []
    for p, page in enumerate(pages, 1):
        lines = sum(max(len(r[1]), len(r[2]), 1) for r in page); lh = 0.155
        H = (lines + len(page) * 0.7 + 3) * lh + 0.6
        fig = plt.figure(figsize=(14, H)); ax = fig.add_axes([0.01, 0.01, 0.98, 0.98]); ax.set_xlim(0, 1); ax.set_ylim(0, H); ax.axis("off")
        y = H - 0.15
        for name, x, al in COLS: ax.text(x, y, name, ha="left" if al == "l" else "right", va="top", fontsize=8.5, fontweight="bold")
        y -= 2 * lh; ax.plot([0, 1], [y + 0.05, y + 0.05], color="#444", lw=0.8)
        for i, row in enumerate(page):
            h = max(len(row[1]), len(row[2]), 1) * lh + 0.7 * lh
            if i % 2 == 0: ax.add_patch(plt.Rectangle((0, y - h + 0.05), 1, h, color="#f1f3f5", lw=0))
            ax.text(COLS[0][1], y, row[0], va="top", fontsize=8, family="monospace")
            ax.text(COLS[1][1], y, "\n".join(row[1]), va="top", fontsize=8, linespacing=1.25)
            ax.text(COLS[2][1], y, "\n".join(row[2]), va="top", fontsize=8, linespacing=1.25)
            for (name, x, al), v in zip(COLS[3:], row[3:]): ax.text(x, y, v, ha="right", va="top", fontsize=8)
            y -= h
        ax.text(0, y - 0.1, f"*2026 is partial: EHRI data through the {asof} release. Counts are new hires plus transfers in, by effective year; sorted by total 2024-26.   Page {p} of {len(pages)}", va="top", fontsize=7.5, color="#555")
        path = f"{outdir}/series_table_{p}.png"; fig.savefig(path, dpi=130); plt.close(fig); paths.append(path)
    return paths

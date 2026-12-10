"""Extract each education-required series' specific degree / coursework requirement, verbatim, from the scraped OPM text.

No paraphrasing: `requirement_passage` is OPM's own wording. Where the cut starts and stops is recorded so it can be audited.
Source text: opm_scraped_requirements_source.csv (scraped from OPM's GS qualification standards by ../opm-educ-req;
engineering series use OPM's GS-0800 group PDF text, student-trainee series use the CSST group standard).
"""
import html, json, re
import pandas as pd

PRIMARY = re.compile(r"^(Basic Requirements|Education:?$|Degree:?$|Qualification Requirements)", re.I)
SECONDARY = re.compile(r"^Individual Occupational Requirements", re.I)
STOP = re.compile(r"^(Specialized Experience|General Experience|Experience\b|Evaluation of Experience|Quality Ranking|Selective|"
                  r"Medical|Physical|Demonstration|Additional Requirements|Series Definition|Series definition)", re.I)


def clean(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()
    return re.sub(r"\s*Back to top\s*$", "", s, flags=re.I)


def from_html(h):
    """Passage from the first Basic Requirements/Education/Degree heading up to the first experience-type heading."""
    parts = re.split(r"(<h[23][^>]*>.*?</h[23]>)", h, flags=re.S)
    secs, cur = [], ("(start)", [])
    for p in parts:
        mm = re.match(r"<h[23][^>]*>(.*?)</h[23]>", p, flags=re.S)
        if mm:
            secs.append(cur); cur = (clean(mm.group(1)), [])
        else:
            cur[1].append(p)
    secs.append(cur)
    heads = [h for h, _ in secs]
    pat = PRIMARY if any(PRIMARY.match(h) for h in heads) else SECONDARY   # prefer the specific heading; fall back to the generic one
    out, started, first, end = [], False, "", "END OF PAGE"
    for head, body in secs:
        if not started and pat.match(head): started, first = True, head
        elif started and STOP.match(head): end = head; break
        if started: out.append((head + ": " if head else "") + clean(" ".join(body)))
    return " ".join(out).strip(), first, end


def from_eng_text(t):
    """Engineering: OPM's GS-0800 group text. Education items (A. degree, B. combination, and the 5-year-program / graduate credit
    provisions) continue after the first block, so the whole text is kept."""
    i = t.find("Basic Requirements")
    return clean(t[i:]), "Basic Requirements", "END OF PAGE"


def from_group(t):
    sents = re.split(r"(?<=[.;:])\s+", clean(t))
    keep = [s for s in sents if re.search(r"\benrol|\bcredit hours|\bsemester hours|\bquarter hours|\bdegree\b|\bgraduat", s, re.I)]
    return " ".join(keep), "CSST group standard: sentences mentioning enrollment/credit hours/degree", "n/a"


# Experience subsections whose heading sits below the h2/h3 level (so the heading split missed them). Deliberately narrow:
# mid-sentence mentions of "specialized experience" and tables that pair education with experience by grade are NOT cut.
TEXT_STOP = re.compile(r"Evaluation of Experience|Specialized Experience:")


def trim_at_text_marker(p):
    m = TEXT_STOP.search(p)
    if not (m and m.start() > 100): return p, ""
    return re.sub(r"\s*Evaluation of$", "", p[:m.start()].strip()), "text marker: " + m.group(0).strip()


EXP_MARK = re.compile(r"Evaluation of Experience|Specialized Experience|General Experience|Additional Experience|Quality Ranking|Selective Placement", re.I)
CUTS = json.load(open("manual_cuts.json"))


def apply_manual(p, spec):
    """Apply documented hand cuts. A marker that is not found is an error, never a silent skip."""
    for a, b in spec["drop"]:
        i = p.find(a)
        assert i >= 0, f"manual cut start not found: {a[:60]}"
        j = len(p) if b is None else p.find(b, i + len(a))
        assert j >= 0, f"manual cut end not found: {b[:60]}"
        p = (p[:i].rstrip() + " " + p[j:].lstrip()).strip()
    return p


HOURS = re.compile(r"(?:at least |a minimum of |minimum of |total(?:ing)? )?(\d+)\s+(semester|quarter)\s+hours?", re.I)


def build(src="opm_scraped_requirements_source.csv", kinds="opm_degree_series_evidence.csv"):
    s = pd.read_csv(src, dtype=str).fillna("")
    k = pd.read_csv(kinds, dtype=str)[["series_num", "requirement_kind"]]
    s = s.merge(k, on="series_num")
    ex = json.load(open("not_education_required.json")); ex.pop("_comment")
    s = s[~s.series_num.isin(ex)]
    rows = []
    for r in s.itertuples():
        if r.requirement_kind == "student enrollment": p, a, b = from_group(r.group_standard_text)
        elif r.requirement_source == "eng_pdf": p, a, b = from_eng_text(r.requirement_text)
        else: p, a, b = from_html(r.requirement_html)
        fallback = ""
        if not p:  # no recognizable heading: keep the whole page text rather than drop it
            p, a, b, fallback = clean(r.requirement_html or r.requirement_text), "(whole page; no heading matched)", "END OF PAGE", "yes"
        cut_method = "heading" if b not in ("END OF PAGE", "n/a") else "none"
        if cut_method == "none" and r.requirement_kind != "student enrollment" and r.requirement_source != "eng_pdf":
            p2, how = trim_at_text_marker(p)
            if how: p, b, cut_method = p2, how, "text marker"
        spec = CUTS["engineering_0800_group"] if r.requirement_source == "eng_pdf" else CUTS.get(r.series_num)
        note = ""
        if spec:
            note = spec.get("note", "")
            if spec["drop"]:
                p = apply_manual(p, spec); b = "manual cut (see manual_cuts.json)"; cut_method = "manual"
        hrs = sorted({f"{n} {u.lower()} hours" for n, u in HOURS.findall(p)}, key=lambda x: int(x.split()[0]))
        rows.append({"series": r.series_num, "opm_title": r.series_title, "requirement_kind": r.requirement_kind,
                     "requirement_passage": p, "passage_starts_at": a, "passage_ends_at": b, "cut_method": cut_method, "note": note, "passage_contains_experience_text": bool(EXP_MARK.search(p)) and r.requirement_kind != "student enrollment", "whole_page_fallback": fallback,
                     "hours_mentioned": "; ".join(hrs),
                     "text_has_combination_of_education_and_experience": bool(re.search(r"combination of education and experience", p, re.I)),
                     "text_mentions_license_or_registration": bool(re.search(r"licens|registered|registration|certif", p, re.I)),
                     "text_mentions_accredited": bool(re.search(r"accredit", p, re.I)),
                     "passage_chars": len(p), "opm_url": r.url})
    add = json.load(open("added_series.json")); add.pop("_comment")
    srcall = pd.read_csv(src, dtype=str).fillna("").set_index("series_num")
    for sid, a in add.items():
        full = clean(srcall.loc[a["source_series"]].requirement_html); i = full.find(a["starts_at"]); assert i >= 0
        p = full[i:]; hrs = sorted({f"{n} {u.lower()} hours" for n, u in HOURS.findall(p)}, key=lambda x: int(x.split()[0]))
        rows.append({"series": sid, "opm_title": a["title"], "requirement_kind": "degree", "requirement_passage": p,
                     "passage_starts_at": a["starts_at"], "passage_ends_at": "END OF VARIANT", "whole_page_fallback": "",
                     "cut_method": "added series", "note": a["reason"], "passage_contains_experience_text": False,
                     "hours_mentioned": "; ".join(hrs),
                     "text_has_combination_of_education_and_experience": bool(re.search(r"combination of education and experience", p, re.I)),
                     "text_mentions_license_or_registration": bool(re.search(r"licens|registered|registration|certif", p, re.I)),
                     "text_mentions_accredited": bool(re.search(r"accredit", p, re.I)),
                     "passage_chars": len(p), "opm_url": srcall.loc[a["source_series"]].url})
    return pd.DataFrame(rows).sort_values("series").reset_index(drop=True)

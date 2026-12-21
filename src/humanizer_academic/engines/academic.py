"""Academic Research Engine: document-level checks that a single regex cannot express.

* in-text citations vs. the reference list (APA author-date, Arabic and English);
* causal wording in a manuscript that describes a correlational design;
* significance wording that contradicts the p value in the same sentence.
"""
from __future__ import annotations

import re
import unicodedata

from ..models import Finding, Severity
from ..text import normalize_digits, references_region, sentences, strip_diacritics

YEAR = r"(?:19|20)\d{2}[a-z]?|n\.d\.|د\.ت"
PAREN = re.compile(rf"\((?P<body>[^()\n]*?(?:{YEAR})[^()\n]*)\)")
NARRATIVE_EN = re.compile(
    rf"(?P<auth>[A-Z][A-Za-z'’\-]+(?:\s+(?:et al\.?|(?:&|and)\s+[A-Z][A-Za-z'’\-]+))?)\s+\((?P<year>{YEAR})(?:[,،][^)]*)?\)"
)
NARRATIVE_AR = re.compile(rf"(?P<auth>[\u0621-\u064a]{{3,}})(?:\s+(?:وآخرون|وآخرين|وزملاؤه))?\s*\((?P<year>{YEAR})(?:[,،][^)]*)?\)")
AR_STOP = {"عام", "العام", "سنة", "السنة", "دراسة", "الدراسة", "منذ", "حتى", "في", "مارس", "يناير", "أبريل", "مايو", "يونيو", "يوليو"}
EN_STOP = {"In", "Since", "By", "From", "Until", "Table", "Figure", "Spring", "Fall", "Summer", "Winter", "January", "March", "May", "June"}
PREFIX = re.compile(r"^\s*(?:see also|see|e\.g\.,?|cf\.|i\.e\.,?|as cited in|انظر|ينظر|مثل|راجع)\s+", re.I)


def norm_name(s: str) -> str:
    s = strip_diacritics(unicodedata.normalize("NFKC", s)).strip().lower()
    s = re.sub("[أإآ]", "ا", s).replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"[^\w\-]", "", s)


def _first_surname(auth: str) -> str:
    auth = PREFIX.sub("", auth.strip())
    auth = re.split(r"\s+(?:et al\.?|&|and|و(?=آخرون|آخرين|زملاؤه))|[,،]|\s+و\s*آخر", auth)[0]
    tokens = auth.split()
    return tokens[-1] if tokens else ""


def extract_citations(text: str, end: int | None = None) -> list[dict]:
    body = text[:end] if end else text
    out = []
    for m in PAREN.finditer(body):
        for piece in re.split(r"[;؛]", m["body"]):
            years = re.findall(YEAR, piece)
            if not years:
                continue
            ym = re.search(YEAR, piece)
            auth = piece[: ym.start()].strip(" ,،")
            if not auth or re.fullmatch(r"[\d\s.,%=<>pnN]+", auth):
                continue
            if re.search(r"\bp\.|\bpp\.|ص\.|\b[A-Za-z]\s*=|[=<>]", auth):
                continue
            sur = _first_surname(auth)
            if not sur or sur in EN_STOP or sur in AR_STOP:
                continue
            for y in years:
                out.append({"surname": sur, "year": y, "start": m.start(), "end": m.end(), "text": m.group()})
    for rx, stop in ((NARRATIVE_EN, EN_STOP), (NARRATIVE_AR, AR_STOP)):
        for m in rx.finditer(body):
            sur = _first_surname(m["auth"])
            if sur in stop or not sur:
                continue
            out.append({"surname": sur, "year": m["year"], "start": m.start(), "end": m.end(), "text": m.group()})
    return out


def extract_references(text: str) -> list[dict]:
    region = references_region(text)
    if not region:
        return []
    start, end = region
    block = text[start:end]
    lines = block.splitlines(keepends=True)
    refs = []
    offset = start
    for i, line in enumerate(lines):
        s = line.strip().lstrip("-*•0123456789. ").strip()
        if i == 0 or len(s) < 12:
            offset += len(line)
            continue
        ym = re.search(rf"\((?P<y>{YEAR})\)|\b(?P<y2>(?:19|20)\d{{2}}[a-z]?)\b", s)
        if not ym:
            offset += len(line)
            continue
        lead = re.split(r"[,،(]", s, maxsplit=1)[0].split()
        sur = lead[-1] if lead else ""
        refs.append({"surname": sur, "year": ym.group("y") or ym.group("y2"), "start": offset, "end": offset + len(line.rstrip("\n")), "text": line.strip()})
        offset += len(line)
    return refs


def citation_crosscheck(text: str) -> tuple[list[Finding], list[str]]:
    notes: list[str] = []
    region = references_region(text)
    if not region:
        notes.append("No reference-list heading found; citation/reference cross-check skipped.")
        return [], notes
    cites = extract_citations(text, region[0])
    refs = extract_references(text)
    if not refs:
        notes.append("Reference heading found but no parsable entries; cross-check skipped.")
        return [], notes
    ref_keys = {(norm_name(r["surname"]), r["year"]) for r in refs}
    ref_names = {norm_name(r["surname"]) for r in refs}
    cite_keys = {(norm_name(c["surname"]), c["year"]) for c in cites}
    out: list[Finding] = []
    seen = set()
    for c in cites:
        key = (norm_name(c["surname"]), c["year"])
        if key in ref_keys or key in seen:
            continue
        seen.add(key)
        if key[0] in ref_names:
            rid, msg, msg_ar = (
                "CITATION_YEAR_MISMATCH",
                f"'{c['surname']} ({c['year']})' is cited, but the reference list has this author with a different year.",
                "سنة النشر في الاستشهاد لا تطابق سنة المرجع نفسه في قائمة المراجع.",
            )
        else:
            rid, msg, msg_ar = (
                "CITATION_NOT_IN_REFERENCES",
                f"'{c['surname']} ({c['year']})' is cited in the text but not found in the reference list.",
                "استشهاد في المتن لا يقابله مرجع في القائمة.",
            )
        out.append(Finding(rid, Severity.REVIEW, "citations", "academic", msg, start=c["start"], end=c["end"],
                           fragment=c["text"], message_ar=msg_ar, data={"surname": c["surname"], "year": c["year"]}))
    for r in refs:
        key = (norm_name(r["surname"]), r["year"])
        if key in cite_keys:
            continue
        out.append(Finding("REFERENCE_NOT_CITED", Severity.REVIEW, "citations", "academic",
                           f"Reference '{r['surname']} ({r['year']})' does not appear to be cited in the text.",
                           start=r["start"], end=r["end"], fragment=r["text"][:120],
                           message_ar="مرجع في القائمة لا يظهر له استشهاد في المتن (تحقق يدويًا، فقد يُستشهد به بصيغة غير قياسية).",
                           data={"surname": r["surname"], "year": r["year"]}))
    notes.append(f"Citation cross-check: {len(cites)} in-text citation(s), {len(refs)} reference entr(y/ies); matched on first author surname + year.")
    return out, notes


CORRELATIONAL = re.compile(r"\bcorrelational\b|\bcross-sectional\b|\bobservational\b|ارتباطي|المنهج الوصفي|دراسة مسحية|المسحي", re.I)
EXPERIMENTAL = re.compile(r"\brandomi[sz]ed\b|\bexperiment(?:al)?\b|\bquasi-experimental\b|\bintervention\b|تجريبي|شبه التجريبي|المجموعة الضابطة|برنامج تدريبي", re.I)
CAUSAL = re.compile(
    r"\b(?:caused?|causes|leads? to|led to|results? in|resulted in|due to the|because of the)\b|\b(?:effect|impact) of\b|يؤدي إلى|أدى إلى|تسبب|يسبب|بسبب|أثر\s+\S+\s+(?:في|على)",
    re.I,
)
SIG_WORD = re.compile(r"\bsignificant(?:ly)?\b|دال(?:ة)?\s*إحصائي|ذات دلالة إحصائية", re.I)
NONSIG_WORD = re.compile(r"\bnon-?significant\b|\bnot (?:statistically )?significant\b|غير دال|عدم وجود فروق دالة|لا توجد فروق ذات دلالة|لم تظهر فروق دالة", re.I)
P_VAL = re.compile(r"(?<![\w])p\s*(?P<op>=|<|>|≤|≥)\s*(?P<v>\d*\.\d+)")


def claims_checks(text: str) -> list[Finding]:
    out: list[Finding] = []
    norm = normalize_digits(text)
    correlational = bool(CORRELATIONAL.search(norm)) and not EXPERIMENTAL.search(norm)
    for a, b in sentences(norm):
        s = norm[a:b]
        if correlational:
            for m in CAUSAL.finditer(s):
                out.append(Finding("CLAIM_CAUSAL_IN_CORRELATIONAL", Severity.REVIEW, "claims", "academic",
                                   "Causal wording in a manuscript that describes a correlational/descriptive design.",
                                   message_ar="صياغة سببية في دراسة تصف تصميمًا ارتباطيًا أو وصفيًا؛ الارتباط لا يثبت السببية.",
                                   start=a + m.start(), end=a + m.end(), fragment=text[a + m.start(): a + m.end()], deterministic=False))
        ps = [(m["op"], float(m["v"])) for m in P_VAL.finditer(s)]
        if not ps or len(ps) > 1:
            continue
        op, v = ps[0]
        nonsig = NONSIG_WORD.search(s)
        sig = SIG_WORD.search(s) if not nonsig else None
        p_sig = (op in "<≤" and v <= 0.05) or (op == "=" and v < 0.05)
        p_nonsig = (op in ">≥" and v >= 0.05) or (op == "=" and v >= 0.05)
        if (sig and p_nonsig) or (nonsig and p_sig):
            m = sig or nonsig
            out.append(Finding("CLAIM_SIGNIFICANCE_MISMATCH", Severity.REVIEW, "claims", "academic",
                               "The significance wording contradicts the p value in the same sentence (alpha = .05 assumed).",
                               message_ar="وصف الدلالة الإحصائية يناقض قيمة p في الجملة نفسها (بافتراض مستوى دلالة .05).",
                               start=a + m.start(), end=a + m.end(), fragment=text[a + m.start(): a + m.end()]))
    return out


def run(text: str) -> tuple[list[Finding], list[str]]:
    f1, notes = citation_crosscheck(text)
    return f1 + claims_checks(text), notes

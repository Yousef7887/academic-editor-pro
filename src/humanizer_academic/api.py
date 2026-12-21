"""Public Python API: analyze, compare, fix, modes."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from functools import lru_cache

from . import __version__
from .engines import academic, arabic, editorial, english, integrity, security, statistics
from .models import Finding, Report, Severity
from .rules import load_rules, rules_dir
from .text import LineIndex, detect_language, mask, protected_spans, regions

LIGHT_KINDS = {"quote", "url", "doi", "code"}
DEFAULT_EXCLUDE = frozenset({"references", "code", "blockquotes"})
EXCLUDABLE = {"references", "code", "blockquotes", "tables", "headings", "quotes"}

NOT_AUTOMATED = [
    "Meaning preservation beyond lexical markers (needs the author or a qualified reader).",
    "Whether cited sources support the claims citing them (needs the sources).",
    "Full i'rab (case analysis) of unvocalised Arabic and full English parsing.",
    "Appropriateness of the research design and statistical tests.",
    "Formatting of the final DOCX/PDF (fonts, RTL layout, tables) - check visually.",
]


@dataclass
class Mode:
    id: str
    name: str
    name_ar: str
    purpose: str
    inputs: str
    outputs: str
    engines: list[str]
    categories: list[str]
    edit_level: str
    limits: str
    default: bool = False
    min_severity: str | None = None
    extra: dict = field(default_factory=dict)


@lru_cache(maxsize=1)
def load_modes() -> dict[str, Mode]:
    data = tomllib.loads((rules_dir() / "modes.toml").read_text(encoding="utf-8"))
    out = {}
    for m in data["mode"]:
        known = {k: m[k] for k in Mode.__dataclass_fields__ if k in m and k != "extra"}
        out[m["id"]] = Mode(**known)
    return out


def _dedupe(findings: list[Finding]) -> list[Finding]:
    best: dict[tuple, Finding] = {}
    for f in findings:
        key = (f.start, f.end, f.category) if f.end > f.start else (f.rule_id, f.start, id(f))
        if key not in best or f.severity.rank > best[key].severity.rank:
            best[key] = f
    return sorted(best.values(), key=lambda f: (f.start, -f.severity.rank, f.rule_id))


def filter_findings(findings: list[Finding], mode: str = "audit", disable: set[str] | None = None,
                    min_severity: str | None = None) -> list[Finding]:
    """Apply the report filters (--disable, the mode's categories, --min-severity or the mode's
    threshold) to findings produced outside `analyze`, such as voice indicators."""
    md = load_modes()[mode]
    disable = disable or set()
    out = [f for f in findings if f.rule_id not in disable]
    if md.categories:
        out = [f for f in out if f.category in md.categories]
    threshold = min_severity or md.min_severity
    if threshold:
        rank = Severity(threshold).rank
        out = [f for f in out if f.severity.rank >= rank]
    return out


def analyze(
    text: str,
    mode: str = "audit",
    lang: str = "auto",
    exclude: set[str] | frozenset[str] = DEFAULT_EXCLUDE,
    enable: set[str] | None = None,
    disable: set[str] | None = None,
    min_severity: str | None = None,
    name: str = "<text>",
) -> Report:
    modes = load_modes()
    if mode not in modes:
        raise ValueError(f"Unknown mode '{mode}'. Available: {', '.join(modes)}")
    md = modes[mode]
    enable, disable = enable or set(), disable or set()
    detected = detect_language(text)
    engines = set(md.engines)
    if lang == "ar":
        engines.discard("english")
    elif lang == "en":
        engines.discard("arabic")
    engines.add("common")

    reg = regions(text)
    excluded_spans = [s for k in exclude if k in reg for s in reg[k]]
    full_mask = mask(text, list(protected_spans(text)) + excluded_spans)
    light_mask = mask(text, list(protected_spans(text, LIGHT_KINDS)) + excluded_spans)

    findings: list[Finding] = []
    rules = load_rules()
    rule_engine_ok = {"arabic", "english", "academic", "statistics", "common"} & engines
    n_rules = 0
    for r in rules:
        if r.engine not in rule_engine_ok:
            continue
        if r.lang == "ar" and lang == "en" or r.lang == "en" and lang == "ar":
            continue
        if (not r.enabled and r.id not in enable) or r.id in disable:
            continue
        n_rules += 1
        findings += r.run(text, light_mask if r.scan_protected else full_mask)

    notes: list[str] = []
    if "arabic" in engines:
        findings += arabic.run(full_mask)
    if "english" in engines:
        findings += english.run(full_mask)
    if "statistics" in engines:
        findings += statistics.run(mask(text, excluded_spans))
    if "academic" in engines:
        f, n = academic.run(mask(text, [s for k in ("code",) for s in reg[k]]))
        findings += f
        notes += n
    if "security" in engines:
        findings += security.run(text)
    if "editorial" in engines:
        ed_lang = lang if lang in ("ar", "en") else None
        for f in editorial.run(full_mask, ed_lang):
            f.fragment = text[f.start:f.end][:120]
            findings.append(f)

    findings = [f for f in findings if f.rule_id not in disable]
    if md.categories:
        findings = [f for f in findings if f.category in md.categories]
    threshold = min_severity or md.min_severity
    if threshold:
        rank = Severity(threshold).rank
        findings = [f for f in findings if f.severity.rank >= rank]
    findings = _dedupe(findings)
    idx = LineIndex(text)
    for f in findings:
        f.line, f.column = idx.locate(f.start)

    rep = Report("humanizer-academic-pro", __version__, mode, name, detected, findings, notes=notes)
    rep.checks_run = sorted(engines - {"integrity", "voice"}) + [f"{n_rules} declarative rules"]
    rep.checks_not_run = list(NOT_AUTOMATED)
    if exclude:
        rep.notes.append("Excluded from language rules: " + ", ".join(sorted(exclude)) + ". Quotations, citations, statistics, URLs and DOIs are always protected.")
    return rep


def editorial_notes(text: str, lang: str = "auto", exclude: set[str] | frozenset[str] = DEFAULT_EXCLUDE) -> list[Finding]:
    """Pattern, repetition and reference-clarity notes on their own (used by `hap voice check`).
    Notes only: no suggestions are applied and none is evidence of AI use."""
    reg = regions(text)
    full_mask = mask(text, list(protected_spans(text)) + [s for k in exclude if k in reg for s in reg[k]])
    out = editorial.run(full_mask, lang if lang in ("ar", "en") else None)
    idx = LineIndex(text)
    for f in out:
        f.fragment = text[f.start:f.end][:120]
        f.line, f.column = idx.locate(f.start)
    return out


def compare(original: str, edited: str, terms: list[str] | None = None, name: str = "<edited>") -> Report:
    result, findings = integrity.compare(original, edited, terms)
    idx = LineIndex(edited)
    for f in findings:
        f.line, f.column = idx.locate(f.start)
    rep = Report("humanizer-academic-pro", __version__, "integrity-compare", name, detect_language(edited), findings, integrity=result)
    rep.checks_run = ["integrity: numbers, statistics, CIs, citations, quotations, URLs/DOIs, tables/figures, terms, negation, hedging, causality, direction, scope, moved values"]
    rep.checks_not_run = [NOT_AUTOMATED[0]]
    return rep


def fix(text: str, rule_ids: set[str] | None = None) -> tuple[str, list[dict]]:
    """Apply only autofix rules with a single unambiguous suggestion. Returns new text and a change log."""
    full_mask = mask(text, list(protected_spans(text)) + [s for k in DEFAULT_EXCLUDE for s in regions(text)[k]])
    candidates: list[Finding] = []
    for r in load_rules():
        if not r.autofix or not r.enabled or (rule_ids and r.id not in rule_ids):
            continue
        for f in r.run(text, full_mask):
            if len(f.suggestions) == 1 and f.severity == Severity.ERROR:
                candidates.append(f)
    candidates.sort(key=lambda f: f.start)
    chosen, last_end = [], -1
    for f in candidates:
        if f.start >= last_end:
            chosen.append(f)
            last_end = f.end
    out = text
    log = []
    for f in reversed(chosen):
        out = out[: f.start] + f.suggestions[0] + out[f.end:]
        log.append({"rule_id": f.rule_id, "original": f.fragment, "replacement": f.suggestions[0], "offset": f.start})
    return out, list(reversed(log))


def bilingual(ar_text: str, en_text: str, name: str = "<bilingual>") -> Report:
    """Cross-language check of protected values: sentences cannot be aligned lexically across
    languages, so numbers, statistics, CIs, citations and DOIs/URLs are compared as document-level
    multisets. Narrative citations are normalised to their years because Arabic and English author
    names are spelled differently."""
    import re as _re
    from collections import Counter

    from .engines.integrity import PROTECTED, _canon, _num_value
    from .text import NUMBER_RE

    def inv(t: str) -> dict[str, Counter]:
        d = {"number": Counter(_num_value(m.group()) for m in NUMBER_RE.finditer(t))}
        for k in ("statistic", "ci", "doi", "url"):
            d[k] = Counter(_re.sub(r"\s+", "", _canon(m.group())).replace("ت(", "t(").replace("ف(", "F(")
                           for m in PROTECTED[k].finditer(t))
        d["citation_years"] = Counter(_re.findall(r"(?:19|20)\d{2}[a-z]?", " ".join(m.group() for m in PROTECTED["citation"].finditer(_canon(t)))))
        return d

    a, b = inv(ar_text), inv(en_text)
    findings = []
    changes = []
    for k in a:
        if a[k] != b[k]:
            only_ar, only_en = dict(a[k] - b[k]), dict(b[k] - a[k])
            sev = Severity.ERROR if k in ("number", "statistic", "ci", "doi") else Severity.REVIEW
            changes.append({"category": k, "severity": sev.value, "only_in_arabic": only_ar, "only_in_english": only_en})
            findings.append(Finding(f"BILINGUAL_{k.upper()}_MISMATCH", sev, "integrity", "integrity",
                                    f"{k}: only in Arabic {only_ar}; only in English {only_en}.",
                                    message_ar="قيم موجودة في إحدى النسختين دون الأخرى؛ تحقق من تطابق النسختين.",
                                    data=changes[-1]))
    rep = Report("humanizer-academic-pro", __version__, "bilingual", name, "mixed", findings)
    rep.integrity = {"summary": {c["category"]: 1 for c in changes}, "changes": [], "moved": [], "bilingual": changes,
                     "sentences_original": 0, "sentences_edited": 0, "sentences_unchanged": 0,
                     "requires_author_approval": bool(changes),
                     "limitation": "Document-level comparison of protected values; meaning equivalence needs a bilingual reader."}
    rep.checks_run = ["bilingual: numbers, statistics, confidence intervals, DOIs/URLs, citation years"]
    rep.checks_not_run = ["Sentence-level meaning equivalence across languages.", "Terminology equivalence (use a glossary)."]
    return rep

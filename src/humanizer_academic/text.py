"""Text utilities: normalisation, segmentation, protected spans and document regions.

Everything here is deterministic and offset-preserving: masking replaces characters with spaces
so that positions reported to the author still point at the original text.
"""
from __future__ import annotations

import bisect
import re
from dataclasses import dataclass

AR_LETTER = "\u0621-\u064a\u0671-\u06d3"
AR_RANGE = re.compile(f"[{AR_LETTER}]")
LATIN_RANGE = re.compile(r"[A-Za-z]")

_DIGITS = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬−٪",
    "0123456789" "0123456789" ".,-%",
)


def normalize_digits(s: str) -> str:
    """Map Arabic-Indic and Eastern Arabic-Indic digits and separators to ASCII."""
    return s.translate(_DIGITS)


def strip_diacritics(s: str) -> str:
    return re.sub("[\u064b-\u0652\u0670\u0640]", "", s)


def detect_language(text: str) -> str:
    """Return 'ar', 'en', 'mixed' or 'unknown' from letter counts (not a semantic judgement)."""
    ar = len(AR_RANGE.findall(text))
    en = len(LATIN_RANGE.findall(text))
    total = ar + en
    if total == 0:
        return "unknown"
    share = ar / total
    if share >= 0.8:
        return "ar"
    if share <= 0.2:
        return "en"
    return "mixed"


class LineIndex:
    """Convert character offsets to 1-based line and column numbers."""

    def __init__(self, text: str):
        self.starts = [0] + [m.end() for m in re.finditer("\n", text)]

    def locate(self, offset: int) -> tuple[int, int]:
        i = bisect.bisect_right(self.starts, offset) - 1
        return i + 1, offset - self.starts[i] + 1


# --------------------------------------------------------------------------- protected spans

STAT_SYMBOLS = (
    r"(?:p|t|F|M|SD|SE|N|n|r|R2|R²|d|g|z|b|B|β|α|ω2|ω²|η2|η²|ηp2|η²p|χ2|χ²|df|ICC|OR|RR|HR|CI|Mdn|U|W|H|κ|"
    r"Cronbach['’]s\s+α|ت|ف|ر)"
)
# A statistic: symbol, optional (df) or [..], operator, value.
STAT_RE = re.compile(
    rf"(?<![\w]){STAT_SYMBOLS}(?:\s*\([^()\n]{{1,40}}\))?\s*(?:=|<|>|≤|≥)\s*[-−+]?\s*[\d٠-٩]*[.٫]?[\d٠-٩]+",
    re.UNICODE,
)
CI_RE = re.compile(r"(?:\d{2}\s?%\s*)?CI\s*\[\s*[-−]?[\d.]+\s*,\s*[-−]?[\d.]+\s*\]")
URL_RE = re.compile(r"https?://[^\s<>\"»)\]]+")
DOI_RE = re.compile(r"\b10\.\d{4,9}/[^\s<>\"»)\]]+")
QUOTE_RE = re.compile(r"«[^»\n]{1,1500}»|“[^”\n]{1,1500}”|\"[^\"\n]{1,1500}\"")
CODE_RE = re.compile(r"`[^`\n]+`")
# Parenthetical citation that contains a year (Latin or Arabic-Indic) or n.d.
CITATION_PAREN_RE = re.compile(
    r"\((?=[^()\n]{0,300}(?:(?:19|20)\d{2}[a-z]?|[١٢][٠٩][٠-٩]{2}|n\.d\.|د\.ت))[^()\n]{2,300}\)"
)
NUMBER_RE = re.compile(r"(?<![\w.٫])[-−+]?(?:[\d٠-٩]+(?:[.,٫٬][\d٠-٩]+)*|[.٫][\d٠-٩]+)(?:\s?[%٪])?")
TABLE_FIG_RE = re.compile(
    r"\b(?:Table|Figure|Fig\.)\s+\d+[A-Za-z]?|(?:الجدول|جدول|الشكل|شكل)\s*(?:رقم\s*)?\(?[\d٠-٩]+\)?",
)


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    kind: str
    text: str


PROTECTED_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("url", URL_RE),
    ("doi", DOI_RE),
    ("quote", QUOTE_RE),
    ("code", CODE_RE),
    ("citation", CITATION_PAREN_RE),
    ("ci", CI_RE),
    ("statistic", STAT_RE),
    ("table_figure", TABLE_FIG_RE),
]


def protected_spans(text: str, kinds: set[str] | None = None) -> list[Span]:
    spans: list[Span] = []
    for kind, rx in PROTECTED_PATTERNS:
        if kinds is not None and kind not in kinds:
            continue
        for m in rx.finditer(text):
            spans.append(Span(m.start(), m.end(), kind, m.group()))
    spans.sort(key=lambda s: (s.start, -s.end))
    return spans


MASK_CHAR = "\ue000"  # private-use: neither a word character nor whitespace


def mask(text: str, spans) -> str:
    """Replace spans with a neutral placeholder (newlines kept) so offsets stay stable.

    The placeholder is not whitespace, so masking never creates spurious double spaces, and it is
    not a word character, so it never forms words that rules could match."""
    chars = list(text)
    for s in spans:
        start, end = (s.start, s.end) if hasattr(s, "start") else s
        for i in range(start, min(end, len(chars))):
            if chars[i] != "\n":
                chars[i] = MASK_CHAR
    return "".join(chars)


# --------------------------------------------------------------------------- document regions

REFERENCES_HEADING = re.compile(
    r"^[ \t]*#{0,6}[ \t]*(?:\d+[.)]?\s*)?(?:References|Reference List|Bibliography|Works Cited|"
    r"المراجع|قائمة المراجع|المصادر والمراجع|المراجع والمصادر|ثبت المراجع)[ \t]*:?[ \t]*$",
    re.MULTILINE | re.IGNORECASE,
)
APPENDIX_HEADING = re.compile(
    r"^[ \t]*#{0,6}[ \t]*(?:Appendix|Appendices|الملاحق|ملحق)\b.*$", re.MULTILINE | re.IGNORECASE
)
FENCE_RE = re.compile(r"^```.*?^```[ \t]*$", re.MULTILINE | re.DOTALL)
BLOCKQUOTE_RE = re.compile(r"^[ \t]*>.*$", re.MULTILINE)
TABLE_LINE_RE = re.compile(r"^[ \t]*\|.*\|[ \t]*$", re.MULTILINE)
HEADING_RE = re.compile(r"^[ \t]*#{1,6}[ \t].*$", re.MULTILINE)


def references_region(text: str) -> tuple[int, int] | None:
    matches = list(REFERENCES_HEADING.finditer(text))
    if not matches:
        return None
    m = matches[-1]
    start = m.start()
    app = APPENDIX_HEADING.search(text, m.end())
    return (start, app.start() if app else len(text))


def regions(text: str) -> dict[str, list[tuple[int, int]]]:
    out: dict[str, list[tuple[int, int]]] = {
        "code": [(m.start(), m.end()) for m in FENCE_RE.finditer(text)],
        "blockquotes": [(m.start(), m.end()) for m in BLOCKQUOTE_RE.finditer(text)],
        "tables": [(m.start(), m.end()) for m in TABLE_LINE_RE.finditer(text)],
        "headings": [(m.start(), m.end()) for m in HEADING_RE.finditer(text)],
        "quotes": [(m.start(), m.end()) for m in QUOTE_RE.finditer(text)],
        "references": [],
    }
    ref = references_region(text)
    if ref:
        out["references"] = [ref]
    return out


# --------------------------------------------------------------------------- sentences

_ABBREV = re.compile(
    r"(?:\b(?:e\.g|i\.e|et al|vs|cf|Dr|Prof|Fig|No|Vol|pp?|ed|eds|Eds|Ed|Jr|Sr|St|approx|resp|ca|n\.d)\.$)|(?:\b[A-Z]\.$)"
)
_SENT_END = re.compile(r"[.!?؟]+[\"”»')\]]*(?=\s)|\n\s*\n|\n")


def sentences(text: str) -> list[tuple[int, int]]:
    """Split into sentence spans with offsets. Conservative about abbreviations and decimals."""
    spans: list[tuple[int, int]] = []
    start = 0
    for m in _SENT_END.finditer(text):
        end = m.end()
        candidate = text[start:end]
        if m.group().strip(" \t") and not m.group().startswith("\n"):
            if _ABBREV.search(text[max(start, m.start() - 12): m.start() + 1]):
                continue
        if candidate.strip():
            lead = len(candidate) - len(candidate.lstrip())
            spans.append((start + lead, start + len(candidate.rstrip())))
        start = end
    if text[start:].strip():
        lead = len(text[start:]) - len(text[start:].lstrip())
        spans.append((start + lead, len(text.rstrip())))
    return spans


def paragraphs(text: str) -> list[tuple[int, int]]:
    out = []
    for m in re.finditer(r"(?:[^\n]+\n?)+", text):
        if m.group().strip():
            out.append((m.start(), m.end()))
    return out


WORD_RE = re.compile(rf"[{AR_LETTER}\u064b-\u0652]+|[A-Za-z]+(?:['’][A-Za-z]+)?")


def words(text: str) -> list[str]:
    return WORD_RE.findall(text)

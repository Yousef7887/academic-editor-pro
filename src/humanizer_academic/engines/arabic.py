"""Arabic Language Engine: programmatic checks beyond single regex rules.

What this engine can and cannot do is documented in docs/arabic-engine.md. In short: it checks
orthography and narrow, context-anchored grammar patterns; it does not parse i'rab of
unvocalised text, and it marks uncertain cases for human review instead of guessing.
"""
from __future__ import annotations

import re

from ..models import Finding, Severity
from ..text import AR_RANGE

ARABIC_INDIC = re.compile(r"[٠-٩]+")
WESTERN = re.compile(r"(?<![A-Za-z])[0-9]+")


def digit_consistency(text: str) -> list[Finding]:
    """Both Arabic-Indic and Western digits are legitimate; mixing them is a consistency issue."""
    if not AR_RANGE.search(text):
        return []
    ai = list(ARABIC_INDIC.finditer(text))
    we = list(WESTERN.finditer(text))
    if not ai or not we:
        return []
    minority = ai if len(ai) <= len(we) else we
    kind = "Arabic-Indic (٠١٢)" if minority is ai else "Western (012)"
    m = minority[0]
    return [Finding(
        "AR_DIGITS_MIXED", Severity.VARIANT, "typography", "arabic",
        f"The document mixes digit systems; {len(minority)} occurrence(s) use {kind}. Both are valid; follow the institution's guide.",
        start=m.start(), end=m.end(), fragment=m.group(),
        message_ar="يخلط النص بين الأرقام الهندية (٠١٢) والعربية الغربية (012)؛ كلاهما مشروع، فاتبع دليل المؤسسة ووحّد الاستخدام. لا تحوّل الأرقام الإحصائية دون مراجعة.",
        data={"arabic_indic": len(ai), "western": len(we)},
    )]


def run(text: str) -> list[Finding]:
    return digit_consistency(text)

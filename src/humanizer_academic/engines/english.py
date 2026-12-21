"""English Language Engine: programmatic checks beyond single regex rules."""
from __future__ import annotations

import re

from ..models import Finding, Severity

# (US, UK) spelling families. Only consistency is checked; both conventions are correct.
SPELLING_PAIRS = [
    ("analyze", "analyse"), ("analyzed", "analysed"), ("analyzing", "analysing"),
    ("behavior", "behaviour"), ("behaviors", "behaviours"), ("behavioral", "behavioural"),
    ("color", "colour"), ("center", "centre"), ("organization", "organisation"),
    ("organizations", "organisations"), ("organize", "organise"), ("utilize", "utilise"),
    ("recognize", "recognise"), ("emphasize", "emphasise"), ("summarize", "summarise"),
    ("program", "programme"), ("modeling", "modelling"), ("labeled", "labelled"),
    ("favor", "favour"), ("favorable", "favourable"), ("labor", "labour"), ("defense", "defence"),
    ("license", "licence"), ("practice", "practise"), ("enrollment", "enrolment"),
    ("judgment", "judgement"), ("randomized", "randomised"), ("standardized", "standardised"),
    ("generalize", "generalise"), ("generalizability", "generalisability"), ("optimize", "optimise"),
]


def spelling_consistency(text: str) -> list[Finding]:
    low = text.lower()
    us_hits, uk_hits = [], []
    for us, uk in SPELLING_PAIRS:
        for m in re.finditer(rf"\b{us}\b", low):
            us_hits.append((m.start(), m.end(), us, uk))
        for m in re.finditer(rf"\b{uk}\b", low):
            uk_hits.append((m.start(), m.end(), uk, us))
    if not us_hits or not uk_hits:
        return []
    minority = uk_hits if len(uk_hits) <= len(us_hits) else us_hits
    label = "British" if minority is uk_hits else "American"
    out = []
    for s, e, _word, other in minority:
        out.append(Finding(
            "EN_SPELLING_MIXED", Severity.VARIANT, "spelling", "english",
            f"Mixed spelling conventions: '{text[s:e]}' is {label}; most of the document uses the other convention ('{other}'). "
            "APA uses American spelling; follow the journal or institution.",
            start=s, end=e, fragment=text[s:e], suggestions=[other],
            message_ar="خلط بين الإملاء البريطاني والأمريكي في النص نفسه؛ وحّد الإملاء وفق دليل المجلة أو المؤسسة.",
        ))
    return out


def run(text: str) -> list[Finding]:
    return spelling_consistency(text)

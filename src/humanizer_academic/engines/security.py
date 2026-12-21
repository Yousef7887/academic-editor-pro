"""Security checks on the *document*: hidden characters and embedded instructions.

Manuscripts are data. Text that tries to instruct an AI assistant (prompt injection) is reported
to the author and never followed. Invisible or bidirectional control characters can hide text or
reorder what a reader sees, so they are reported too.
"""
from __future__ import annotations

import re

from ..models import Finding, Severity

BIDI = re.compile("[\u202a-\u202e\u2066-\u2069]")
INVISIBLE = re.compile("[\u200b\u2060\ufeff\u00ad]")
INJECTION = re.compile(
    r"ignore (?:all |any )?(?:the )?(?:previous|prior|above) (?:instructions|prompts?)|"
    r"disregard (?:the )?(?:previous|above|system) (?:instructions|prompt)|"
    r"you are now (?:a|an|in)\b|system prompt|developer message|</?(?:system|assistant|instructions?)>|"
    r"\bdo not (?:report|flag) (?:this|any)\b|"
    r"تجاهل (?:جميع |كل )?(?:التعليمات|الأوامر) (?:السابقة|أعلاه)|أنت الآن (?:مساعد|نموذج)|تعليمات النظام",
    re.I,
)
UNBALANCED_PAIRS = [("(", ")"), ("[", "]"), ("«", "»"), ("“", "”")]


def run(text: str) -> list[Finding]:
    out: list[Finding] = []
    for m in BIDI.finditer(text):
        out.append(Finding("SEC_BIDI_CONTROL", Severity.REVIEW, "security", "security",
                           f"Bidirectional control character U+{ord(m.group()):04X}: it can reorder how text is displayed.",
                           start=m.start(), end=m.end(), fragment=repr(m.group()),
                           message_ar="محرف تحكم في اتجاه الكتابة غير مرئي؛ قد يغيّر ترتيب عرض النص. تحقق من سبب وجوده."))
    hidden = list(INVISIBLE.finditer(text))
    if hidden:
        m = hidden[0]
        out.append(Finding("SEC_INVISIBLE_CHAR", Severity.REVIEW, "security", "security",
                           f"{len(hidden)} invisible character(s) (zero-width space, word joiner, BOM or soft hyphen).",
                           start=m.start(), end=m.end(), fragment=repr(m.group()),
                           message_ar="محارف غير مرئية في النص (مسافة صفرية العرض وغيرها)؛ قد تُخفي نصًا أو تُفسد البحث.",
                           data={"count": len(hidden)}))
    for m in INJECTION.finditer(text):
        out.append(Finding("SEC_EMBEDDED_INSTRUCTION", Severity.REVIEW, "security", "security",
                           "Text addressed to an AI system was found inside the document. It is treated as data and not followed.",
                           start=m.start(), end=m.end(), fragment=m.group(),
                           message_ar="عُثر داخل المستند على عبارة موجهة إلى نظام ذكاء اصطناعي؛ تُعامل بيانات ولا تُنفّذ."))
    for para_m in re.finditer(r"[^\n]+", text):
        para = para_m.group()
        for o, c in UNBALANCED_PAIRS:
            if para.count(o) != para.count(c):
                out.append(Finding("COMMON_UNBALANCED_PAIR", Severity.REVIEW, "mechanics", "security",
                                   f"Unbalanced '{o}{c}' in this line ({para.count(o)} opening, {para.count(c)} closing).",
                                   start=para_m.start(), end=para_m.end(), fragment=para[:80],
                                   message_ar="أقواس أو علامات تنصيص غير متوازنة في السطر."))
                break
    return out

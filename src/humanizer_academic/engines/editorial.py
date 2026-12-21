"""Editorial notes: pattern consistency, repetition and clarity of reference.

These are prompts for the author's judgement, never corrections. The engine:

- returns notes at `style` severity with no suggested replacement, so nothing is rewritten
  automatically (`hap fix` never applies them);
- treats none of them as evidence about who or what wrote the text: varied or uniform sentences,
  repeated words and demonstratives are ordinary features of human academic prose;
- skips quotations, citations, statistics, URLs and DOIs, because the caller passes masked text.

Arabic and English are handled separately; each check states the language it applies to.
"""
from __future__ import annotations

import re
import statistics as st

from ..models import Finding, Severity
from ..text import AR_RANGE, detect_language, paragraphs, sentences, words

NOT_AI_EVIDENCE = "Editorial note for the author; not evidence of AI or of any authorship."
NOT_AI_EVIDENCE_AR = "ملاحظة تحريرية للباحث، وليست دليلًا على الكتابة بالذكاء الاصطناعي أو على هوية الكاتب."

_DIACRITICS = re.compile(r"[\u064b-\u0652\u0640]")

STOP_EN = {
    "the", "a", "an", "and", "or", "but", "of", "in", "on", "at", "to", "for", "from", "by", "with", "as", "is", "are",
    "was", "were", "be", "been", "being", "that", "this", "these", "those", "it", "its", "their", "they", "them", "we",
    "our", "which", "who", "whom", "than", "then", "there", "not", "no", "also", "such", "into", "between", "both",
    "each", "more", "most", "other", "have", "has", "had", "will", "would", "can", "could", "may", "might", "should",
    "after", "before", "about", "while", "when", "where", "however", "therefore",
}
STOP_AR = {
    "في", "من", "إلى", "الى", "على", "عن", "مع", "أن", "إن", "ان", "التي", "الذي", "الذين", "اللذين", "هذا", "هذه",
    "ذلك", "تلك", "كما", "قد", "لم", "لن", "لا", "ما", "هو", "هي", "هم", "بين", "عند", "كان", "كانت", "يكون", "تكون",
    "أو", "او", "ثم", "حيث", "إذ", "أي", "كل", "بعض", "غير", "بعد", "قبل", "حتى", "لدى", "وفق", "خلال", "نحو", "أكثر",
    "وقد", "فقد", "وهو", "وهي", "وفي", "ومن", "كذلك", "أيضًا", "أيضا", "عليه", "عليها", "فيه", "فيها", "منه", "منها",
}

SELF_FIRST_EN = re.compile(r"\b(?:we|our|us)\b", re.I)
SELF_THIRD_EN = re.compile(r"\bthe\s+(?:researcher|researchers|author|authors|present\s+writer)\b", re.I)
SELF_FIRST_AR = re.compile(r"(?<![\w])(?:نحن|نرى|لاحظنا|وجدنا|استخدمنا|أجرينا|توصلنا|دراستنا|بحثنا|أرى|لاحظت|وجدت)(?![\w])")
SELF_THIRD_AR = re.compile(r"(?<![\w])(?:و?ال(?:باحث|باحثة|باحثان|باحثون|باحثين))(?![\w])")

# A demonstrative or pronoun opening a sentence and followed directly by a verb: the reader has
# to work out what "this" refers to. Followed by a noun ("This result", "هذه النتيجة") it is clear.
EN_DEMONSTRATIVE = re.compile(
    r"^(This|These|That|Those|It)\s+(is|are|was|were|has|have|had|can|could|may|might|will|would|"
    r"shows?|suggests?|indicates?|means?|demonstrates?|implies|implied|reflects?|confirms?|supports?|"
    r"highlights?|leads?|led|makes?|made|explains?|affects?|underlines?|reveals?|gives?|gave|allows?|allowed|provides?|provided)\b"
)
# Covered already by the declarative rule EN_VAGUE_THIS; not reported twice.
EN_VAGUE_THIS = re.compile(r"^This\s+(?:shows|suggests|indicates|means|demonstrates|implies)\b")
EN_IT_IDIOMS = re.compile(r"^It\s+(?:is|was|has\s+been|may\s+be|might\s+be|can\s+be|could\s+be|would\s+be|should\s+be|will\s+be)\s+"
                          r"(?:\w+\s+){0,2}(?:that|to|whether|unclear|clear|possible|likely|important|necessary|noted|evident|argued|recommended)\b",
                          re.I)
AR_DEMONSTRATIVE = re.compile(r"^(?:و|ف)?(هذا|هذه|ذلك|تلك|هؤلاء|هذان|هاتان)\s+(\S+)")
# Idioms in which the demonstrative is clear: «هذا وقد», «ذلك أن», «ذلك لأن».
AR_DEM_EXAMPLE = {"هذا": "هذا الفرق", "هذه": "هذه النتيجة", "ذلك": "ذلك الأثر", "تلك": "تلك النتيجة",
                  "هؤلاء": "هؤلاء الطلبة", "هذان": "هذان المتغيران", "هاتان": "هاتان المجموعتان"}
AR_DEM_OK_NEXT = {"وقد", "أن", "أنّ", "لأن", "لأنّ", "بأن", "بأنّ", "ما", "كله", "كلّه", "إضافة"}


def _norm_ar(w: str) -> str:
    return _DIACRITICS.sub("", w)


def _note(rule_id: str, message: str, message_ar: str, start: int, end: int, text: str, data: dict | None = None) -> Finding:
    d = {"not_ai_evidence": True, "auto_rewrite": False}
    d.update(data or {})
    return Finding(rule_id, Severity.STYLE, "editorial", "editorial", f"{message} {NOT_AI_EVIDENCE}",
                   start=start, end=end, fragment=text[start:end][:120],
                   message_ar=f"{message_ar} {NOT_AI_EVIDENCE_AR}", data=d)


def _sentence_spans(text: str) -> list[tuple[int, int]]:
    return [(a, b) for a, b in sentences(text) if words(text[a:b])]


# ---------------------------------------------------------------------------------- pattern

def pattern_consistency(text: str, lang: str) -> list[Finding]:
    out: list[Finding] = []
    # 1. A paragraph whose sentence length departs markedly from the rest of the document.
    paras = []
    for a, b in paragraphs(text):
        lens = [len(words(text[a + x:a + y])) for x, y in sentences(text[a:b])]
        lens = [n for n in lens if n]
        if len(lens) >= 2:
            paras.append((a, b, st.mean(lens)))
    if len(paras) >= 4:
        for i, (a, b, m) in enumerate(paras):
            others = [p[2] for j, p in enumerate(paras) if j != i]
            mu, sd = st.mean(others), st.pstdev(others)
            if abs(m - mu) >= max(2 * sd, 8):
                longer = m > mu
                out.append(_note(
                    "EDIT_PATTERN_SHIFT",
                    f"This paragraph's sentences average {m:.0f} words against {mu:.0f} in the rest of the document; "
                    f"check whether the {'longer' if longer else 'shorter'} sentences are intended (e.g., a list or a definition).",
                    f"متوسط طول الجملة في هذه الفقرة {m:.0f} كلمة مقابل {mu:.0f} في بقية النص؛ تأكد أن هذا الاختلاف في النسق مقصود.",
                    a, b, text, {"paragraph_mean": round(m, 1), "document_mean": round(mu, 1)}))
    # 2. Mixed ways of referring to the researcher(s).
    first = SELF_FIRST_AR if lang == "ar" else SELF_FIRST_EN
    third = SELF_THIRD_AR if lang == "ar" else SELF_THIRD_EN
    f_hits, t_hits = list(first.finditer(text)), list(third.finditer(text))
    if f_hits and t_hits:
        minority = f_hits if len(f_hits) < len(t_hits) else t_hits
        m = minority[0]
        out.append(_note(
            "EDIT_SELF_REFERENCE_MIXED",
            f"The text refers to the researcher both in the first person ({len(f_hits)}) and the third person ({len(t_hits)}); "
            "keep one convention unless the switch is deliberate.",
            f"يشير النص إلى الباحث بضمير المتكلم ({len(f_hits)}) وبصيغة الغائب «الباحث» ({len(t_hits)})؛ وحّد الصيغة ما لم يكن التحول مقصودًا.",
            m.start(), m.end(), text, {"first_person": len(f_hits), "third_person": len(t_hits)}))
    return out


# ---------------------------------------------------------------------------------- repetition

def _opener(sentence: str, lang: str) -> str:
    w = words(sentence)
    if not w:
        return ""
    if lang == "ar":
        first = _norm_ar(w[0])
        return first
    first = w[0].lower()
    if first in {"the", "a", "an"} and len(w) > 1:
        return f"{first} {w[1].lower()}"
    return first


def repetition(text: str, lang: str) -> list[Finding]:
    out: list[Finding] = []
    sents = _sentence_spans(text)
    opener_runs: list[tuple[set[str], int, int]] = []
    # 1. Three or more consecutive sentences opening the same way.
    i = 0
    while i < len(sents):
        op = _opener(text[sents[i][0]:sents[i][1]], lang)
        j = i + 1
        while op and j < len(sents) and _opener(text[sents[j][0]:sents[j][1]], lang) == op:
            j += 1
        if op and j - i >= 3:
            a, b = sents[i][0], sents[j - 1][1]
            opener_runs.append((set(op.split()), a, b))
            out.append(_note(
                "EDIT_REPEATED_OPENER",
                f"{j - i} consecutive sentences open with '{op}'; consider varying the openings if the repetition is not deliberate (e.g., parallel listing).",
                f"تبدأ {j - i} جمل متتالية بـ«{op}»؛ نوّع بدايات الجمل إن لم يكن التكرار مقصودًا (كالتعداد المتوازي).",
                a, b, text, {"opener": op, "count": j - i}))
        i = max(j, i + 1)
    # 2. The same content word three or more times within a short stretch (40 words).
    stop = STOP_AR if lang == "ar" else STOP_EN
    toks = []
    for m in re.finditer(r"[^\s]+", text):
        ws = words(m.group())
        if len(ws) != 1:
            continue
        w = _norm_ar(ws[0]) if lang == "ar" else ws[0].lower()
        if len(w) < 4 or w in stop:
            continue
        toks.append((w, m.start(), m.end()))
    word_pos = []
    all_words = list(re.finditer(r"\S+", text))
    pos_index = {m.start(): k for k, m in enumerate(all_words)}
    for w, s, e in toks:
        word_pos.append((w, pos_index.get(s, 0), s, e))
    paras = paragraphs(text)
    by_word: dict[tuple[str, int], list[tuple[int, int, int]]] = {}
    for w, k, s, e in word_pos:
        para = next((p for p in paras if p[0] <= s < p[1]), (0, len(text)))
        by_word.setdefault((w, para[0]), []).append((k, s, e))
    for (w, _para), occ in by_word.items():
        for n in range(len(occ) - 2):
            if occ[n + 2][0] - occ[n][0] <= 40:
                if any(w in ops and a <= occ[n][1] < b for ops, a, b in opener_runs):
                    break  # already reported as a repeated opening
                count = len(occ)
                out.append(_note(
                    "EDIT_REPEATED_WORD",
                    f"'{w}' occurs {count} times in this paragraph (three within 40 words). "
                    "Keep it if it is a technical term (consistent terms aid precision); otherwise consider a pronoun or restructuring.",
                    f"تتكرر «{w}» {count} مرات في هذه الفقرة (ثلاث منها ضمن 40 كلمة). أبقها إن كانت مصطلحًا (ثبات المصطلح أدق)، وإلا فكّر في ضمير أو إعادة بناء الجملة.",
                    occ[n][1], occ[n][2], text, {"word": w, "count_in_paragraph": count}))
                break
    return out


# ---------------------------------------------------------------------------------- reference clarity

def reference_clarity(text: str, lang: str) -> list[Finding]:
    out: list[Finding] = []
    for a, b in _sentence_spans(text):
        s = text[a:b]
        if lang == "ar":
            m = AR_DEMONSTRATIVE.match(s)
            if not m:
                continue
            nxt = _norm_ar(m.group(2)).strip("،,.:؛")
            if nxt.startswith("ال") or nxt in AR_DEM_OK_NEXT or not AR_RANGE.search(nxt):
                continue
            out.append(_note(
                "EDIT_UNCLEAR_REFERENCE",
                f"The sentence opens with '{m.group(1)}' followed by a verb; the reader may not know what it refers to. Consider naming it (e.g., '{AR_DEM_EXAMPLE[m.group(1)]}').",
                f"تبدأ الجملة بـ«{m.group(1)}» يليها فعل، وقد لا يتضح للقارئ ما تشير إليه؛ فكّر في تسمية المشار إليه (مثل: «{AR_DEM_EXAMPLE[m.group(1)]}»).",
                a, a + m.end(2), text, {"demonstrative": m.group(1)}))
        else:
            m = EN_DEMONSTRATIVE.match(s)
            if not m or EN_VAGUE_THIS.match(s) or EN_IT_IDIOMS.match(s):
                continue
            out.append(_note(
                "EDIT_UNCLEAR_REFERENCE",
                f"The sentence opens with '{m.group(1)}' followed directly by a verb; the antecedent may be unclear. Consider naming it (e.g., '{m.group(1)} finding').",
                f"تبدأ الجملة بـ«{m.group(1)}» يليها فعل مباشرة، وقد لا يتضح المرجع؛ فكّر في تسمية المشار إليه.",
                a, a + m.end(2), text, {"demonstrative": m.group(1)}))
    return out


def run(text: str, lang: str | None = None) -> list[Finding]:
    """`text` should be masked (protected spans replaced) by the caller."""
    lang = lang or detect_language(text)
    if lang not in ("ar", "en"):
        # Mixed text: apply each language's checks only where that language dominates the paragraph.
        out: list[Finding] = []
        for a, b in paragraphs(text):
            pl = detect_language(text[a:b])
            if pl in ("ar", "en"):
                for f in run(text[a:b], pl):
                    if f.rule_id != "EDIT_PATTERN_SHIFT":
                        f.start, f.end = f.start + a, f.end + a
                        out.append(f)
        return out
    return pattern_consistency(text, lang) + repetition(text, lang) + reference_clarity(text, lang)

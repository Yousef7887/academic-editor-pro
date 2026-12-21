"""Academic Integrity Guard: compare an original and an edited manuscript.

The guard aligns sentences, then checks, sentence by sentence, whether protected material changed:
numbers, statistics, citations, quotations, DOIs/URLs, table and figure references, and author-
defined terms. It also tracks meaning markers that a token count alone misses: negation, hedging,
causal wording, direction of effects and scope quantifiers. A value that disappears from one
sentence and reappears in another is reported as *moved* (a binding change), not as unchanged.

Limits: alignment is lexical. The guard cannot prove that two sentences mean the same thing; it
reports what changed so that the author can approve or reject each substantive edit.
"""
from __future__ import annotations

import difflib
import re
from collections import Counter

from ..models import Finding, Severity
from ..text import (
    CI_RE,
    CITATION_PAREN_RE,
    DOI_RE,
    NUMBER_RE,
    QUOTE_RE,
    STAT_RE,
    TABLE_FIG_RE,
    URL_RE,
    normalize_digits,
    sentences,
    words,
)

P = r"(?<![\w\u064b-\u0652])(?:[وف])?"
E = r"(?![\w\u064b-\u0652])"


def _wl(*items: str) -> re.Pattern:
    return re.compile(P + "(?:" + "|".join(items) + ")" + E, re.I)


MARKERS = {
    "negation": _wl(r"not", r"no", r"never", r"none", r"nor", r"neither", r"without", r"cannot", r"\w+n['’]t",
                    r"nobody", r"nothing", r"لا", r"لم", r"لن", r"ليس", r"ليست", r"ليسوا", r"غير", r"عدم", r"بدون", r"دون"),
    "hedging": _wl(r"may", r"might", r"could", r"suggests?", r"suggested", r"possibly", r"likely", r"appears?",
                   r"seems?", r"tends?", r"potentially", r"perhaps", r"probably", r"قد", r"ربما", r"يحتمل", r"يُحتمل",
                   r"لعل", r"يبدو", r"يرجح", r"يُرجّح", r"محتمل", r"غالبًا", r"غالبا", r"يمكن"),
    "causal": _wl(r"causes?", r"caused", r"because", r"due", r"leads?", r"led", r"results? in", r"resulted",
                  r"therefore", r"thus", r"consequently", r"hence", r"effect of", r"impact of",
                  r"بسبب", r"يؤدي", r"أدى", r"تؤدي", r"أدت", r"يسبب", r"تسبب", r"نتيجة", r"لذلك", r"لذا", r"ومن ثم", r"أثر"),
    "scope": _wl(r"all", r"every", r"always", r"each", r"some", r"most", r"many", r"few", r"only", r"entire",
                 r"جميع", r"كل", r"كافة", r"بعض", r"معظم", r"أغلب", r"فقط", r"دائمًا", r"دائما", r"جميعهم"),
}
UP = _wl(r"increased?", r"increases", r"higher", r"more", r"greater", r"larger", r"positive(?:ly)?", r"improved?",
         r"improvement", r"rise", r"rose", r"above", r"gain", r"better", r"stronger",
         r"أعلى", r"أكبر", r"أكثر", r"ارتفاع", r"ارتفع", r"ارتفعت", r"زيادة", r"زاد", r"زادت", r"يزيد", r"تزيد",
         r"موجب", r"موجبة", r"طردي", r"طردية", r"تحسن", r"تحسّن", r"أفضل")
DOWN = _wl(r"decreased?", r"decreases", r"lower", r"less", r"fewer", r"smaller", r"negative(?:ly)?", r"declined?",
           r"reduction", r"reduced", r"fall", r"fell", r"below", r"loss", r"worse", r"weaker",
           r"أقل", r"أدنى", r"أصغر", r"انخفاض", r"انخفض", r"انخفضت", r"نقص", r"نقصان", r"تراجع", r"تراجعت", r"يقل",
           r"تقل", r"سالب", r"سالبة", r"عكسي", r"عكسية", r"أسوأ")

PROTECTED = {
    "statistic": STAT_RE, "ci": CI_RE, "citation": CITATION_PAREN_RE, "quote": QUOTE_RE,
    "url": URL_RE, "doi": DOI_RE, "table_figure": TABLE_FIG_RE,
}
SEVERITY = {
    "number": Severity.ERROR, "statistic": Severity.ERROR, "ci": Severity.ERROR, "citation": Severity.ERROR,
    "quote": Severity.ERROR, "url": Severity.ERROR, "doi": Severity.ERROR, "table_figure": Severity.ERROR,
    "term": Severity.REVIEW, "negation": Severity.REVIEW, "hedging": Severity.REVIEW, "causal": Severity.REVIEW,
    "scope": Severity.REVIEW, "direction": Severity.REVIEW,
}
AR_LABEL = {
    "number": "رقم", "statistic": "قيمة إحصائية", "ci": "فترة ثقة", "citation": "استشهاد", "quote": "اقتباس مباشر",
    "url": "رابط", "doi": "DOI", "table_figure": "إحالة إلى جدول أو شكل", "term": "مصطلح محمي",
    "negation": "النفي", "hedging": "التحفظ العلمي", "causal": "العلاقة السببية", "scope": "نطاق التعميم",
    "direction": "اتجاه الفرق أو العلاقة",
}


def _canon(s: str) -> str:
    return re.sub(r"\s+", " ", normalize_digits(s)).strip()


def _key(s: str) -> str:
    """Sentence identity: whitespace-insensitive, but digit systems count as a change."""
    return re.sub(r"\s+", " ", s).strip()


def _num_value(s: str) -> str:
    t = normalize_digits(s).replace(" ", "").replace("%", "")
    t = t.replace(",", "") if re.fullmatch(r"[-+]?\d{1,3}(?:,\d{3})+(?:\.\d+)?", t) else t.replace(",", ".")
    try:
        v = float(t)
        return repr(round(v, 10))
    except ValueError:
        return t


def features(sentence: str, terms: list[str]) -> dict:
    f: dict = {}
    nums = [m.group() for m in NUMBER_RE.finditer(sentence)]
    f["number"] = Counter(_num_value(n) for n in nums)
    f["number_raw"] = Counter(re.sub(r"\s+", "", n) for n in nums)
    f["number_seq"] = [_num_value(n) for n in nums]
    for k, rx in PROTECTED.items():
        f[k] = Counter(_canon(m.group()) for m in rx.finditer(sentence))
    for k, rx in MARKERS.items():
        f[k] = Counter(m.group().lower().lstrip("وف") if re.match("[وف]", m.group()) and len(m.group()) > 2 else m.group().lower()
                       for m in rx.finditer(sentence))
    f["direction"] = [("+" if UP.fullmatch(w) else "-") for w in re.findall(r"[\w\u064b-\u0652]+", sentence)
                      if UP.fullmatch(w) or DOWN.fullmatch(w)]
    f["term"] = Counter({t: sentence.count(t) for t in terms if t in sentence})
    return f


def _tokens(s: str) -> set[str]:
    return {w.lower() for w in words(s)} | {_num_value(m.group()) for m in NUMBER_RE.finditer(s)}


def _sim(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta and not tb:
        return 1.0
    return len(ta & tb) / max(1, len(ta | tb))


def _align_block(A: list[str], B: list[str]) -> list[tuple[int | None, int | None]]:
    """Monotonic alignment (Needleman-Wunsch style) for a small block of unequal sentences."""
    n, m = len(A), len(B)
    if n == 0:
        return [(None, j) for j in range(m)]
    if m == 0:
        return [(i, None) for i in range(n)]
    if n * m > 40000:  # keep runtime bounded on pathological inputs
        k = min(n, m)
        return [(i, i) for i in range(k)] + [(i, None) for i in range(k, n)] + [(None, j) for j in range(k, m)]
    gap = -0.15
    score = [[0.0] * (m + 1) for _ in range(n + 1)]
    back = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        score[i][0], back[i][0] = i * gap, 1
    for j in range(1, m + 1):
        score[0][j], back[0][j] = j * gap, 2
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = _sim(A[i - 1], B[j - 1])
            diag = score[i - 1][j - 1] + (s if s >= 0.2 else -1.0)
            up, left = score[i - 1][j] + gap, score[i][j - 1] + gap
            best = max(diag, up, left)
            score[i][j] = best
            back[i][j] = 0 if best == diag else (1 if best == up else 2)
    out = []
    i, j = n, m
    while i > 0 or j > 0:
        b = back[i][j] if i > 0 and j > 0 else (1 if i > 0 else 2)
        if b == 0:
            out.append((i - 1, j - 1)); i -= 1; j -= 1
        elif b == 1:
            out.append((i - 1, None)); i -= 1
        else:
            out.append((None, j - 1)); j -= 1
    return out[::-1]


def _pair_replacements(pairs):
    """Turn a deletion immediately followed by an insertion (or vice versa) into a replacement,
    so that a rewritten sentence is compared feature by feature instead of as removed + added."""
    out, i = [], 0
    while i < len(pairs):
        dels, adds, j = [], [], i
        while j < len(pairs) and (pairs[j][0] is None) != (pairs[j][1] is None):
            (dels if pairs[j][1] is None else adds).append(pairs[j])
            j += 1
        if j > i:
            k = min(len(dels), len(adds))
            out += [(dels[x][0], adds[x][1]) for x in range(k)] + dels[k:] + adds[k:]
            i = j
        else:
            out.append(pairs[i])
            i += 1
    return out


def align(A: list[str], B: list[str]) -> list[tuple[int | None, int | None]]:
    sm = difflib.SequenceMatcher(a=[_key(x) for x in A], b=[_key(x) for x in B], autojunk=False)
    pairs: list[tuple[int | None, int | None]] = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            pairs += [(i1 + k, j1 + k) for k in range(i2 - i1)]
        else:
            sub = _align_block(A[i1:i2], B[j1:j2])
            pairs += [(None if a is None else a + i1, None if b is None else b + j1) for a, b in sub]
    return _pair_replacements(pairs)


def compare(original: str, edited: str, terms: list[str] | None = None) -> tuple[dict, list[Finding]]:
    terms = terms or []
    sa, sb = sentences(original), sentences(edited)
    A = [original[a:b] for a, b in sa]
    B = [edited[a:b] for a, b in sb]
    pairs = align(A, B)
    changes: list[dict] = []
    removed_pool: dict[tuple[str, str], list[int]] = {}
    added_pool: dict[tuple[str, str], list[int]] = {}

    for ia, ib in pairs:
        ta = A[ia] if ia is not None else ""
        tb = B[ib] if ib is not None else ""
        if ia is not None and ib is not None and _key(ta) == _key(tb):
            continue
        fa, fb = features(ta, terms), features(tb, terms)
        base = {"original": ta, "edited": tb, "original_index": ia, "edited_index": ib,
                "edited_span": list(sb[ib]) if ib is not None else None}
        if ia is None or ib is None:
            prot = sum(sum(fa[k].values()) + sum(fb[k].values()) for k in list(PROTECTED) + ["number"])
            kind = "sentence_removed" if ib is None else "sentence_added"
            changes.append({**base, "category": kind,
                            "severity": (Severity.ERROR if prot else Severity.REVIEW).value,
                            "removed": {k: dict(fa[k]) for k in list(PROTECTED) + ["number"] if fa[k]},
                            "added": {k: dict(fb[k]) for k in list(PROTECTED) + ["number"] if fb[k]}})
            idx = len(changes) - 1
            for k in list(PROTECTED) + ["number"]:
                for item in (fa[k] if ib is None else fb[k]):
                    (removed_pool if ib is None else added_pool).setdefault((k, item), []).append(idx)
            continue
        # numbers: value changes vs format-only changes vs order (binding) changes
        if fa["number"] != fb["number"]:
            rem, add = fa["number"] - fb["number"], fb["number"] - fa["number"]
            changes.append({**base, "category": "number", "severity": "error", "removed": dict(rem), "added": dict(add)})
            for item in rem:
                removed_pool.setdefault(("number", item), []).append(len(changes) - 1)
            for item in add:
                added_pool.setdefault(("number", item), []).append(len(changes) - 1)
        elif fa["number_raw"] != fb["number_raw"]:
            changes.append({**base, "category": "number_format", "severity": "style",
                            "removed": dict(fa["number_raw"] - fb["number_raw"]), "added": dict(fb["number_raw"] - fa["number_raw"])})
        common = fa["number"] & fb["number"]
        seq_a = [x for x in fa["number_seq"] if x in common]
        seq_b = [x for x in fb["number_seq"] if x in common]
        if len(common) > 1 and seq_a != seq_b:
            changes.append({**base, "category": "value_order", "severity": "review",
                            "removed": {"order": seq_a}, "added": {"order": seq_b}})
        for k in list(PROTECTED) + ["term"] + list(MARKERS):
            if fa[k] != fb[k]:
                rem, add = fa[k] - fb[k], fb[k] - fa[k]
                changes.append({**base, "category": k, "severity": SEVERITY[k].value, "removed": dict(rem), "added": dict(add)})
        if fa["direction"] != fb["direction"]:
            changes.append({**base, "category": "direction", "severity": "review",
                            "removed": {"signs": fa["direction"]}, "added": {"signs": fb["direction"]}})

    # values that left one sentence and arrived in another: a binding change
    moved = []
    for key in set(removed_pool) & set(added_pool):
        moved.append({"category": "value_moved", "severity": "review", "item_type": key[0], "item": key[1],
                      "from_change": removed_pool[key], "to_change": added_pool[key]})

    summary = Counter(c["category"] for c in changes)
    summary.update(Counter(m["category"] for m in moved))
    result = {
        "sentences_original": len(A),
        "sentences_edited": len(B),
        "sentences_unchanged": sum(1 for a, b in pairs if a is not None and b is not None and _key(A[a]) == _key(B[b])),
        "summary": dict(summary),
        "changes": changes,
        "moved": moved,
        "requires_author_approval": any(c["severity"] in ("error", "review") for c in changes) or bool(moved),
        "limitation": "Lexical alignment and marker counts. Does not prove semantic equivalence; every listed change needs the author's decision.",
    }
    findings = []
    for c in changes:
        sev = Severity(c["severity"])
        span = c["edited_span"] or [0, 0]
        label = AR_LABEL.get(c["category"], c["category"])
        findings.append(Finding(
            f"INTEGRITY_{c['category'].upper()}", sev, "integrity", "integrity",
            f"{c['category']} changed: removed {c['removed']} added {c['added']}",
            start=span[0], end=span[1], fragment=(c["edited"] or c["original"])[:160],
            message_ar=f"تغيّر في: {label}. يلزم اعتماد الباحث لهذا التعديل.", data={"removed": c["removed"], "added": c["added"]},
        ))
    for mv in moved:
        findings.append(Finding("INTEGRITY_VALUE_MOVED", Severity.REVIEW, "integrity", "integrity",
                                f"{mv['item_type']} '{mv['item']}' moved to a different sentence; check that it is still attached to the same variable and group.",
                                message_ar="انتقلت قيمة محمية إلى جملة أخرى؛ تحقق من أنها ما زالت مرتبطة بالمتغير والمجموعة نفسيهما.",
                                data=mv))
    return result, findings

"""Author Voice | صوت الباحث (optional, local, deletable).

Builds a numeric profile from samples of the researcher's own writing that the researcher
chooses, then reports where an edited text drifts from it. Arabic and English samples are
profiled separately and an edited text is only ever compared with the profile for its own
language. The profile stores aggregate statistics and counts of a fixed list of marker words:
never sentences, never file names, never free text typed by the user, and nothing is sent off
the machine. The only words in the file are marker words from the built-in lists below, with counts.

Every language profile carries a sufficiency level. Below the minimum the tool says that the
samples are not enough to judge and reports no drift at all, instead of guessing.

Its purpose is to *preserve the researcher's own voice while editing*, not to imitate another
writer, and its indicators are never evidence about who or what wrote a text.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import statistics as st
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from ..models import Finding, Severity
from ..text import detect_language, paragraphs, sentences, words

PROFILE_VERSION = 2

# Sufficiency thresholds, per language. Below MIN_* the samples are not enough to judge.
MIN_WORDS, MIN_SENTENCES = 300, 15
ADEQUATE_WORDS, ADEQUATE_SAMPLES = 1000, 2
# An edited text shorter than this gives unstable averages; drift is not judged.
MIN_EDITED_WORDS = 80
LANGUAGES = ("ar", "en")

CONNECTORS = [
    # Arabic
    "إذ", "حيث", "كما", "بالإضافة", "علاوة", "فضلًا", "لذلك", "لذا", "ومن ثم", "وعليه", "غير أن", "إلا أن",
    "بينما", "في حين", "أي", "أيضًا", "بل", "لكن", "ولكن", "مع ذلك", "وبالتالي", "نتيجة لذلك", "من جهة", "من ناحية",
    # English
    "however", "therefore", "moreover", "furthermore", "thus", "hence", "in addition", "consequently",
    "nevertheless", "whereas", "although", "in contrast", "for example", "for instance", "similarly", "indeed",
]
HEDGES = ["قد", "ربما", "يبدو", "يُحتمل", "يحتمل", "يرجح", "may", "might", "could", "suggest", "suggests",
          "likely", "possibly", "appears", "seems", "tend", "tends"]
FIRST_PERSON = ["أنا", "نحن", "نرى", "أرى", "الباحث", "الباحثة", "الباحثان", "I", "we", "our", "my", "us"]
PASSIVE_EN = re.compile(r"\b(?:is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?\w+(?:ed|en)\b", re.I)
PASSIVE_AR = re.compile(r"(?<![\w])(?:تم|تمت|يتم|تتم)\s")
# Pairs of interchangeable terms: the profile records which one the author prefers.
TERM_PAIRS = [
    ("استبانة", "استبيان"), ("أداة الدراسة", "أداة البحث"), ("عينة الدراسة", "عينة البحث"),
    ("المجموعة التجريبية", "المجموعة المعالجة"), ("التغذية الراجعة", "التغذية المرتدة"), ("فاعلية", "فعالية"),
    ("participants", "subjects"), ("questionnaire", "survey"), ("pretest", "pre-test"), ("posttest", "post-test"),
    ("feedback", "comments"), ("effect size", "magnitude of effect"),
]


def _rate(count: int, n_words: int) -> float:
    return round(1000.0 * count / max(1, n_words), 3)


def _count_phrases(text: str, phrases: list[str]) -> Counter:
    c = Counter()
    for p in phrases:
        rx = re.compile(rf"(?<![\w]){re.escape(p)}(?![\w])", re.I if p.isascii() else 0)
        n = len(rx.findall(text))
        if n:
            c[p] = n
    return c


def measure(text: str) -> dict:
    sents = [text[a:b] for a, b in sentences(text)]
    sent_lens = [len(words(s)) for s in sents if words(s)]
    paras = paragraphs(text)
    para_sent = [len(sentences(text[a:b])) for a, b in paras]
    w = words(text)
    n = len(w)
    lw = [x.lower() for x in w]
    window = 100
    mattr = (
        st.mean(len(set(lw[i: i + window])) / window for i in range(0, max(1, n - window + 1), 25))
        if n >= window else (len(set(lw)) / max(1, n))
    )
    terms = {}
    for a, b in TERM_PAIRS:
        ca, cb = text.count(a), text.count(b)
        if ca or cb:
            terms[f"{a}|{b}"] = {"first": ca, "second": cb}
    return {
        "language": detect_language(text),
        "words": n,
        "sentences": len(sent_lens),
        "sentence_length_mean": round(st.mean(sent_lens), 2) if sent_lens else 0.0,
        "sentence_length_sd": round(st.pstdev(sent_lens), 2) if len(sent_lens) > 1 else 0.0,
        "paragraph_sentences_mean": round(st.mean(para_sent), 2) if para_sent else 0.0,
        "word_length_mean": round(st.mean(len(x) for x in w), 2) if w else 0.0,
        "lexical_diversity_mattr": round(mattr, 3),
        "passive_per_1000": _rate(len(PASSIVE_EN.findall(text)) + len(PASSIVE_AR.findall(text)), n),
        "hedges_per_1000": _rate(sum(_count_phrases(text, HEDGES).values()), n),
        "first_person_per_1000": _rate(sum(_count_phrases(text, FIRST_PERSON).values()), n),
        "connectors": dict(_count_phrases(text, CONNECTORS)),
        "term_preferences": terms,
        "arabic_comma_per_1000": _rate(text.count("،"), n),
        "arabic_indic_digits": bool(re.search(r"[٠-٩]", text)),
    }


def sufficiency(n_words: int, n_sentences: int, n_samples: int) -> dict:
    """Say plainly whether the samples are enough to judge drift."""
    if n_words < MIN_WORDS or n_sentences < MIN_SENTENCES:
        return {"level": "insufficient", "judge": False,
                "reason": f"{n_words} words / {n_sentences} sentences; at least {MIN_WORDS} words and {MIN_SENTENCES} sentences are needed to judge.",
                "reason_ar": f"العينة {n_words} كلمة و{n_sentences} جملة، وهذا لا يكفي للحكم؛ يلزم {MIN_WORDS} كلمة و{MIN_SENTENCES} جملة على الأقل."}
    if n_words < ADEQUATE_WORDS or n_samples < ADEQUATE_SAMPLES:
        return {"level": "limited", "judge": True,
                "reason": f"{n_words} words in {n_samples} sample(s); indicators are tentative. {ADEQUATE_WORDS}+ words from {ADEQUATE_SAMPLES}+ texts are recommended.",
                "reason_ar": f"العينة {n_words} كلمة في {n_samples} نص؛ المؤشرات أولية. يُستحسن {ADEQUATE_WORDS} كلمة فأكثر من نصّين أو أكثر."}
    return {"level": "adequate", "judge": True,
            "reason": f"{n_words} words in {n_samples} samples.",
            "reason_ar": f"العينة {n_words} كلمة في {n_samples} نصوص؛ كافية لمؤشرات وصفية."}


# What a profile may contain. Everything else (for example a free-text note or a file name written
# by version 1) is dropped on save and on `summary`, so nothing the researcher typed reaches the file.
SOURCE_KEYS = ("sample", "sha256", "words", "language", "used")


def build(paths: list[Path], consent_confirmed: bool = False, lang: str = "auto") -> dict:
    """Profile each language separately. `lang` forces one language for every sample.

    `consent_confirmed` records only that the researcher confirmed the samples are their own
    writing; no free text is stored."""
    groups: dict[str, list[str]] = {}
    sources = []
    for i, p in enumerate(paths, 1):
        t = p.read_text(encoding="utf-8-sig")
        detected = detect_language(t) if lang == "auto" else lang
        sources.append({"sample": i, "sha256": hashlib.sha256(t.encode("utf-8")).hexdigest()[:16],
                        "words": len(words(t)), "language": detected,
                        "used": detected in LANGUAGES})
        if detected in LANGUAGES:
            groups.setdefault(detected, []).append(t)
    if not groups:
        raise ValueError("No Arabic or English sample found. Mixed-language samples cannot be profiled; "
                         "split them by language or pass --lang ar|en.")
    languages = {}
    for code, texts in groups.items():
        m = measure("\n\n".join(texts))
        m["language"] = code
        m["samples"] = len(texts)
        languages[code] = {"metrics": m, "sufficiency": sufficiency(m["words"], m["sentences"], len(texts))}
    return {
        "profile_version": PROFILE_VERSION,
        "created_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "purpose": "Preserve the researcher's own voice during editing. Not for imitating another writer or evading detection.",
        "consent_confirmed": bool(consent_confirmed),
        "sources": sources,
        "stores_raw_text": False,
        "processing": "local; no network",
        "languages": languages,
    }


METRIC_KEYS = ("language", "samples", "words", "sentences", "sentence_length_mean", "sentence_length_sd",
               "paragraph_sentences_mean", "word_length_mean", "lexical_diversity_mattr", "passive_per_1000",
               "hedges_per_1000", "first_person_per_1000", "connectors", "term_preferences",
               "arabic_comma_per_1000", "arabic_indic_digits")


def _clean_metrics(m: dict) -> dict:
    """Only known numeric fields, and marker words only from the built-in lists."""
    out = {k: m[k] for k in METRIC_KEYS if k in m}
    out["connectors"] = {k: v for k, v in m.get("connectors", {}).items() if k in CONNECTORS}
    pairs = {f"{a}|{b}" for a, b in TERM_PAIRS}
    out["term_preferences"] = {k: v for k, v in m.get("term_preferences", {}).items() if k in pairs}
    return out


def _languages(profile: dict) -> dict:
    """Read v2 profiles and upgrade v1 profiles (a single combined `metrics` block) in memory."""
    if "languages" in profile:
        return {code: {"metrics": _clean_metrics(e["metrics"]), "sufficiency": e["sufficiency"]}
                for code, e in profile["languages"].items() if code in LANGUAGES}
    m = profile.get("metrics", {})
    code = m.get("language")
    if code not in LANGUAGES:
        return {}
    n_samples = len(profile.get("sources", [])) or 1
    return {code: {"metrics": _clean_metrics(m), "sufficiency": sufficiency(m.get("words", 0), m.get("sentences", 0), n_samples)}}


def redact(profile: dict) -> dict:
    """Keep only aggregate fields. Drops free text (version 1 `consent_note`) and file names
    (version 1 `sources[].name`), and rebuilds `languages` from the metrics."""
    sources = []
    for i, s in enumerate(profile.get("sources", []), 1):
        kept = {k: s[k] for k in SOURCE_KEYS if k in s}
        kept.setdefault("sample", i)
        sources.append(kept)
    return {"profile_version": PROFILE_VERSION, "created_utc": profile.get("created_utc"),
            "purpose": "Preserve the researcher's own voice during editing. Not for imitating another writer or evading detection.",
            "consent_confirmed": bool(profile.get("consent_confirmed", False)),
            "sources": sources, "stores_raw_text": False, "processing": "local; no network",
            "languages": _languages(profile)}


def summary(profile: dict) -> dict:
    """What `voice show` prints: the redacted profile (settings, sufficiency, metrics)."""
    return redact(profile)


def save(profile: dict, path: Path) -> None:
    path.write_text(json.dumps(redact(profile), ensure_ascii=False, indent=2), encoding="utf-8")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def delete(path: Path) -> bool:
    if path.exists():
        path.unlink()
        return True
    return False


def check(edited: str, profile: dict, original: str | None = None) -> tuple[dict, list[Finding]]:
    cur = measure(edited)
    lang = cur["language"]
    langs = _languages(profile)
    result = {"language": lang, "edited_metrics": cur, "drift": {},
              "note": "Descriptive style indicators only; they are not evidence of authorship or of AI use."}
    if lang not in LANGUAGES:
        result.update(status="not_judged", reason="The edited text is mixed or has no Arabic/English letters; check each language separately.",
                      reason_ar="النص المعدّل مختلط اللغة؛ افحص كل لغة على حدة.")
        return result, []
    if lang not in langs:
        result.update(status="no_profile_for_language",
                      reason=f"The profile has no {lang} samples; drift is not judged across languages.",
                      reason_ar="لا توجد في الملف عينات بلغة النص المعدّل، ولا تُقارن لغة بأخرى.")
        return result, []
    entry = langs[lang]
    suff = entry["sufficiency"]
    result["sufficiency"] = suff
    if not suff["judge"]:
        result.update(status="insufficient", reason=suff["reason"], reason_ar=suff["reason_ar"])
        return result, []
    if cur["words"] < MIN_EDITED_WORDS:
        result.update(status="insufficient",
                      reason=f"The edited text has {cur['words']} words; at least {MIN_EDITED_WORDS} are needed for stable averages.",
                      reason_ar=f"النص المعدّل {cur['words']} كلمة فقط، ويلزم {MIN_EDITED_WORDS} كلمة على الأقل لمؤشرات مستقرة.")
        return result, []
    result["status"] = "judged" if suff["level"] == "adequate" else "judged_tentatively"
    base = entry["metrics"]
    result["profile_metrics"] = base
    orig = measure(original) if original else None
    findings: list[Finding] = []
    drift = result["drift"]
    tentative = "" if suff["level"] == "adequate" else " (tentative: limited samples)"
    tentative_ar = "" if suff["level"] == "adequate" else " (مؤشر أولي لأن العينة محدودة)"

    def flag(rid, msg, msg_ar, data):
        findings.append(Finding(rid, Severity.STYLE, "voice", "voice", msg + tentative, message_ar=msg_ar + tentative_ar,
                                deterministic=True, data={**data, "not_ai_evidence": True}))
    sd = max(base["sentence_length_sd"], 1.0)
    z = (cur["sentence_length_mean"] - base["sentence_length_mean"]) / sd
    drift["sentence_length_z"] = round(z, 2)
    if abs(z) >= 1.0:
        flag("VOICE_SENTENCE_LENGTH", f"Mean sentence length {cur['sentence_length_mean']} vs. profile {base['sentence_length_mean']} words.",
             "متوسط طول الجملة ابتعد عن أسلوب الكاتب المعتاد.", {"current": cur["sentence_length_mean"], "profile": base["sentence_length_mean"]})
    for key, label_ar in (("hedges_per_1000", "معدل عبارات التحفظ"), ("first_person_per_1000", "الإشارة إلى الذات"),
                          ("passive_per_1000", "المبني للمجهول")):
        b, c = base[key], cur[key]
        ratio = (c + 1) / (b + 1)
        drift[key] = {"profile": b, "current": c}
        if ratio >= 2 or ratio <= 0.5:
            flag(f"VOICE_{key.split('_per')[0].upper()}", f"{key}: {c} vs. profile {b}.",
                 f"{label_ar} تغيّر بوضوح عن أسلوب الكاتب.", {"profile": b, "current": c})
    new_conn = sorted(set(cur["connectors"]) - set(base["connectors"]) - (set(orig["connectors"]) if orig else set()))
    if new_conn:
        drift["new_connectors"] = new_conn
        flag("VOICE_NEW_CONNECTORS", f"Connectors not found in the author's samples: {', '.join(new_conn)}.",
             "أدوات ربط لا تظهر في نصوص الكاتب الأصلية؛ تأكد أنها تناسب أسلوبه.", {"connectors": new_conn})
    for pair, counts in base["term_preferences"].items():
        a, b = pair.split("|")
        pref = a if counts["first"] >= counts["second"] else b
        other = b if pref == a else a
        if cur["term_preferences"].get(pair, {}).get("second" if pref == a else "first", 0) > 0:
            flag("VOICE_TERM_PREFERENCE", f"The author prefers '{pref}' but the edited text uses '{other}'.",
                 f"يفضّل الكاتب «{pref}» بينما يستخدم النص المعدّل «{other}».", {"preferred": pref, "used": other})
    return result, findings


def similarity(a: dict, b: dict) -> float:
    """A rough 0-1 closeness between two metric sets (used in tests and reports)."""
    keys = ["sentence_length_mean", "word_length_mean", "hedges_per_1000", "passive_per_1000", "first_person_per_1000"]
    d = sum(abs(a[k] - b[k]) / (abs(a[k]) + abs(b[k]) + 1e-9) for k in keys) / len(keys)
    return round(1 - min(1.0, d), 3) if not math.isnan(d) else 0.0

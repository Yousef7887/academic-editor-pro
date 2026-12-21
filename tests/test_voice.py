"""Author Voice | صوت الباحث: local, aggregate-only, per-language, deletable, honest about small samples.

Every text below is synthetic and written for these tests. None comes from a thesis, a manuscript
or participant data.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from humanizer_academic.engines import voice

ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}

# Synthetic Arabic sentences about an invented course; numbers vary so the sample is not one sentence repeated.
AR_SENTENCES = [
    "قد تشير النتائج الأولية إلى أن الاستبانة أداة مناسبة لقياس الاتجاه نحو الكتابة في المقرر رقم {n}.",
    "ويرى الباحث أن حجم العينة محدود، ومن ثم فإن تعميم النتائج يحتاج إلى قدر من الحذر.",
    "كما يُحتمل أن تؤثر مدة التطبيق في درجات الطلبة، لذلك سُجّلت مدة كل جلسة بدقة.",
    "وقد طُبّقت الاستبانة على مجموعتين متكافئتين في الفصل الدراسي {n} قبل بدء البرنامج.",
    "غير أن بعض الفقرات احتاجت إلى صياغة أوضح، إذ لم يفهمها عدد من المشاركين في التجربة الاستطلاعية.",
    "وعليه عُدّلت ثلاث فقرات بعد مراجعة المحكّمين، ثم أُعيد حساب معامل الثبات للأداة كاملة.",
    "ويبدو أن التغذية الراجعة المكتوبة أكثر نفعًا للطلبة الذين يكتبون مسودات متعددة قبل التسليم.",
    "في حين لم يظهر فرق واضح لدى الطلبة الذين اكتفوا بمسودة واحدة خلال الأسبوع {n}.",
]
EN_SENTENCES = [
    "The findings may suggest that the questionnaire is a suitable measure of attitudes towards writing in course {n}.",
    "However, the sample is small, and therefore any generalisation needs some caution.",
    "We recorded the length of each session because duration could affect the scores.",
    "The questionnaire was administered to two comparable groups in term {n} before the programme began.",
    "Some items needed clearer wording, although most participants understood them in the pilot.",
    "Three items were revised after expert review, and the reliability of the whole scale was recomputed.",
    "Written feedback appears more useful for students who draft several versions before submission.",
    "In contrast, no clear difference emerged for students who submitted a single draft in week {n}.",
]


def synth(sentences, n_sentences, offset=0):
    out, para = [], []
    for i in range(n_sentences):
        para.append(sentences[(i + offset) % len(sentences)].format(n=i + 1 + offset))
        if len(para) == 4:
            out.append(" ".join(para))
            para = []
    if para:
        out.append(" ".join(para))
    return "\n\n".join(out) + "\n"


AR_TEXT = synth(AR_SENTENCES, 32)          # about 450 words: limited
EN_TEXT = synth(EN_SENTENCES, 32)
AR_LONG_A, AR_LONG_B = synth(AR_SENTENCES, 64), synth(AR_SENTENCES, 64, offset=3)   # adequate together
SHORT_AR = "قد تشير النتائج إلى أن الأداة مناسبة. ويرى الباحث أن العينة محدودة."


def hap(*args):
    return subprocess.run([sys.executable, "-m", "humanizer_academic", *args], capture_output=True, text=True,
                          encoding="utf-8", env=ENV, cwd=ROOT)


class VoiceProfile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.files = {}
        for name, text in {"ar_sample.txt": AR_TEXT, "en_sample.txt": EN_TEXT, "short.txt": SHORT_AR,
                           "ar_a.txt": AR_LONG_A, "ar_b.txt": AR_LONG_B,
                           "mixed.txt": AR_SENTENCES[0].format(n=1) + " " + EN_SENTENCES[0].format(n=1)}.items():
            (self.dir / name).write_text(text, encoding="utf-8")
            self.files[name] = self.dir / name
        self.prof_path = self.dir / "profile.json"

    def tearDown(self):
        self.tmp.cleanup()

    # --- privacy -----------------------------------------------------------------------------
    def test_profile_stores_no_text_and_no_file_names(self):
        prof = voice.build([self.files["ar_sample.txt"], self.files["en_sample.txt"]])
        voice.save(prof, self.prof_path)
        raw = self.prof_path.read_text(encoding="utf-8")
        self.assertFalse(prof["stores_raw_text"])
        for s in AR_SENTENCES + EN_SENTENCES:
            fragment = s.split("{")[0][:40]
            self.assertNotIn(fragment, raw)
        self.assertNotIn("ar_sample", raw)
        self.assertNotIn("en_sample", raw)
        self.assertEqual(len(prof["sources"][0]["sha256"]), 16)
        self.assertEqual(prof["processing"], "local; no network")

    def test_no_free_text_is_stored(self):
        prof = voice.build([self.files["ar_sample.txt"]], consent_confirmed=True)
        voice.save(prof, self.prof_path)
        raw = self.prof_path.read_text(encoding="utf-8")
        self.assertIn('"consent_confirmed": true', raw)
        self.assertNotIn("consent_note", raw)

    def test_only_builtin_marker_words_in_profile(self):
        prof = json.loads(json.dumps(voice.build([self.files["ar_sample.txt"], self.files["en_sample.txt"]])))
        for entry in prof["languages"].values():
            self.assertTrue(set(entry["metrics"]["connectors"]) <= set(voice.CONNECTORS))
            pairs = {f"{a}|{b}" for a, b in voice.TERM_PAIRS}
            self.assertTrue(set(entry["metrics"]["term_preferences"]) <= pairs)

    def test_version_1_profile_redacted_on_show_and_save(self):
        m = voice.measure(AR_TEXT)
        m["connectors"]["private phrase from a thesis"] = 3
        v1 = {"profile_version": 1, "consent_note": "Chapter 2 of my thesis, Sultan Qaboos University",
              "sources": [{"name": "thesis_chapter2_private.txt", "sha256": "0" * 16, "words": 450}],
              "stores_raw_text": False, "metrics": m}
        for out in (json.dumps(voice.summary(v1), ensure_ascii=False),):
            self.assertNotIn("thesis", out)
            self.assertNotIn("Chapter 2", out)
            self.assertNotIn("private phrase", out)
        voice.save(v1, self.prof_path)
        raw = self.prof_path.read_text(encoding="utf-8")
        self.assertNotIn("thesis", raw)
        self.assertNotIn("Chapter 2", raw)

    def test_delete(self):
        voice.save(voice.build([self.files["ar_sample.txt"]]), self.prof_path)
        self.assertTrue(voice.delete(self.prof_path))
        self.assertFalse(self.prof_path.exists())
        self.assertFalse(voice.delete(self.prof_path))

    def test_profile_is_json_serialisable(self):
        json.dumps(voice.build([self.files["ar_sample.txt"]]))

    # --- per-language profiles ------------------------------------------------------------------
    def test_arabic_and_english_profiled_separately(self):
        prof = voice.build([self.files["ar_sample.txt"], self.files["en_sample.txt"]])
        self.assertEqual(set(prof["languages"]), {"ar", "en"})
        ar, en = prof["languages"]["ar"]["metrics"], prof["languages"]["en"]["metrics"]
        self.assertEqual((ar["language"], ar["samples"]), ("ar", 1))
        self.assertEqual((en["language"], en["samples"]), ("en", 1))
        self.assertTrue(any(c.isascii() for c in en["connectors"]))
        self.assertFalse(any(c.isascii() for c in ar["connectors"]))

    def test_english_text_checked_against_english_profile_only(self):
        prof = voice.build([self.files["ar_sample.txt"], self.files["en_sample.txt"]])
        result, findings = voice.check(EN_TEXT, prof)
        self.assertEqual(result["language"], "en")
        self.assertEqual(result["status"], "judged_tentatively")
        self.assertEqual(findings, [])

    def test_no_cross_language_judgement(self):
        prof = voice.build([self.files["ar_sample.txt"]])
        result, findings = voice.check(EN_TEXT, prof)
        self.assertEqual(result["status"], "no_profile_for_language")
        self.assertEqual(findings, [])

    def test_mixed_sample_is_skipped_not_merged(self):
        prof = voice.build([self.files["ar_sample.txt"], self.files["mixed.txt"]])
        self.assertEqual(set(prof["languages"]), {"ar"})
        self.assertEqual([s["used"] for s in prof["sources"]], [True, False])

    # --- sufficiency ----------------------------------------------------------------------------
    def test_short_sample_is_insufficient_and_not_judged(self):
        prof = voice.build([self.files["short.txt"]])
        self.assertEqual(prof["languages"]["ar"]["sufficiency"]["level"], "insufficient")
        edited = AR_TEXT.replace("الاستبانة", "الاستبيان")
        result, findings = voice.check(edited, prof)
        self.assertEqual(result["status"], "insufficient")
        self.assertIn("لا يكفي للحكم", result["reason_ar"])
        self.assertEqual(findings, [])

    def test_short_edited_text_is_not_judged(self):
        prof = voice.build([self.files["ar_sample.txt"]])
        result, findings = voice.check(SHORT_AR, prof)
        self.assertEqual(result["status"], "insufficient")
        self.assertEqual(findings, [])

    def test_levels(self):
        limited = voice.build([self.files["ar_sample.txt"]])["languages"]["ar"]["sufficiency"]
        adequate = voice.build([self.files["ar_a.txt"], self.files["ar_b.txt"]])["languages"]["ar"]["sufficiency"]
        self.assertEqual(limited["level"], "limited")
        self.assertEqual(adequate["level"], "adequate")

    # --- drift ----------------------------------------------------------------------------------
    def test_unchanged_text_no_drift(self):
        prof = voice.build([self.files["ar_a.txt"], self.files["ar_b.txt"]])
        result, findings = voice.check(AR_LONG_A, prof)
        self.assertEqual(result["status"], "judged")
        self.assertEqual(findings, [])

    def test_drift_detected_and_marked_not_ai_evidence(self):
        prof = voice.build([self.files["ar_a.txt"], self.files["ar_b.txt"]])
        edited = (AR_LONG_A.replace("الاستبانة", "الاستبيان").replace("قد ", "").replace("يُحتمل أن ", "")
                  + "\n\nعلاوة على ذلك، وبالتالي تحسّن الأداء.")
        _, findings = voice.check(edited, prof)
        got = {f.rule_id for f in findings}
        self.assertIn("VOICE_TERM_PREFERENCE", got)
        self.assertIn("VOICE_NEW_CONNECTORS", got)
        self.assertTrue(all(f.data["not_ai_evidence"] and not f.suggestions for f in findings))

    def test_tentative_wording_for_limited_samples(self):
        prof = voice.build([self.files["ar_sample.txt"]])
        _, findings = voice.check(AR_TEXT.replace("الاستبانة", "الاستبيان"), prof)
        self.assertTrue(findings)
        self.assertTrue(all("tentative" in f.message and "أولي" in f.message_ar for f in findings))

    def test_version_1_profile_still_loads(self):
        v1 = {"profile_version": 1, "sources": [{"name": "x", "sha256": "0" * 16, "words": 450}],
              "stores_raw_text": False, "metrics": voice.measure(AR_TEXT)}
        result, findings = voice.check(AR_TEXT, v1)
        self.assertEqual(result["status"], "judged_tentatively")
        self.assertEqual(findings, [])


class VoiceCli(unittest.TestCase):
    def test_build_check_show_delete(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "s.txt").write_text(EN_TEXT, encoding="utf-8")
            (d / "short.txt").write_text(SHORT_AR, encoding="utf-8")
            prof = d / "p.json"
            r = hap("voice", "build", str(d / "s.txt"), str(d / "short.txt"), "--profile", str(prof), "--own-writing")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("en:", r.stdout)
            self.assertIn("insufficient", r.stdout)
            shown = json.loads(hap("voice", "show", "--profile", str(prof)).stdout)
            self.assertEqual(set(shown["languages"]), {"ar", "en"})
            self.assertTrue(shown["consent_confirmed"])
            self.assertEqual(shown, json.loads(prof.read_text(encoding="utf-8")))  # show prints exactly what is stored
            self.assertNotIn("s.txt", prof.read_text(encoding="utf-8"))
            (d / "e.txt").write_text(EN_TEXT, encoding="utf-8")
            r = hap("voice", "check", str(d / "e.txt"), "--profile", str(prof))
            self.assertIn("0 voice drift indicator(s)", r.stdout)
            (d / "a.txt").write_text(AR_TEXT, encoding="utf-8")
            r = hap("voice", "check", str(d / "a.txt"), "--profile", str(prof))
            self.assertIn("Voice drift NOT judged", r.stdout)
            r = hap("voice", "delete", "--profile", str(prof))
            self.assertIn("Deleted.", r.stdout)
            self.assertFalse(prof.exists())

    def test_check_profile_respects_report_filters(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "s.txt").write_text(AR_TEXT, encoding="utf-8")
            prof = d / "p.json"
            hap("voice", "build", str(d / "s.txt"), "--profile", str(prof))
            (d / "e.txt").write_text(AR_TEXT.replace("الاستبانة", "الاستبيان"), encoding="utf-8")

            def rule_ids(*extra):
                r = hap("check", str(d / "e.txt"), "--profile", str(prof), "--format", "json", *extra)
                return {f["rule_id"] for f in json.loads(r.stdout)["findings"]}

            self.assertIn("VOICE_TERM_PREFERENCE", rule_ids())
            self.assertNotIn("VOICE_TERM_PREFERENCE", rule_ids("--disable", "VOICE_TERM_PREFERENCE"))
            self.assertFalse({i for i in rule_ids("--min-severity", "error") if i.startswith("VOICE_")})
            self.assertFalse({i for i in rule_ids("--mode", "minimal") if i.startswith("VOICE_")})  # mode threshold: error

    def test_help_names_product_and_keeps_command(self):
        r = hap("--help")
        self.assertIn("Academic Editor Pro", r.stdout)
        self.assertIn("Humanizer Academic Pro", r.stdout)
        self.assertIn("usage: hap", r.stdout)
        r = hap("voice", "--help")
        self.assertIn("صوت الباحث", r.stdout)


if __name__ == "__main__":
    unittest.main()

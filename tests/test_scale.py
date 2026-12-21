"""Long and bilingual documents: runtime bound and stable offsets."""
import time
import unittest

from humanizer_academic.api import analyze, compare

PARA_AR = "أظهرت النتائج وجود فروق ذات دلالة احصائية بين المجموعتين، t(58) = 5.21, p < .001، كما تم إستخدام الاختبار البعدي (العمري، 2020).\n"
PARA_EN = "The results show a difference between groups, F(1, 58) = 27.1, p < .001, d = 1.35 (Smith, 2020).\n"


class Scale(unittest.TestCase):
    def test_long_bilingual_document(self):
        text = (PARA_AR + PARA_EN) * 600  # ~150k characters, 1200 paragraphs
        t0 = time.perf_counter()
        rep = analyze(text)
        elapsed = time.perf_counter() - t0
        self.assertLess(elapsed, 30, f"analysis took {elapsed:.1f}s")
        qata = [f for f in rep.findings if f.rule_id == "AR_HAMZA_QATA"]
        self.assertEqual(len(qata), 600)
        last = qata[-1]
        self.assertEqual(text[last.start:last.end], "احصائية")

    def test_long_compare(self):
        a = (PARA_AR + PARA_EN) * 300
        b = a.replace("p < .001", "p < .01", 1)
        t0 = time.perf_counter()
        rep = compare(a, b)
        self.assertLess(time.perf_counter() - t0, 30)
        self.assertEqual(rep.integrity["summary"].get("statistic"), 1)


if __name__ == "__main__":
    unittest.main()

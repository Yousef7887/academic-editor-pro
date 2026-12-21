"""The 13 behaviours tested in v2.0 (tests/test_scrub.py at commit b0e7cf5), re-expressed for v3.

v2 rule ids map to v3 ids: AR_HAMZA -> AR_HAMZA_QATA, AR_WASL -> AR_HAMZA_WASL,
EN_AGREEMENT -> EN_AGREEMENT_PLURAL_SUBJECT, AR_SPIN/EN_SPIN -> CLAIM_EQUIVALENCE_FROM_NULL.
"""
import unittest

from humanizer_academic.api import analyze, compare
from humanizer_academic.models import Severity


def first(text, **kw):
    return analyze(text, **kw).findings[0]


def changed(a, b):
    return compare(a, b).integrity["summary"]


class V2Parity(unittest.TestCase):
    def test_arabic(self): self.assertEqual(first("دلالة احصائية").rule_id, "AR_HAMZA_QATA")
    def test_wasl(self): self.assertEqual(first("إستخدام").rule_id, "AR_HAMZA_WASL")
    def test_english(self): self.assertEqual(first("The results shows a difference.").rule_id, "EN_AGREEMENT_PLURAL_SUBJECT")
    def test_legitimate(self): self.assertEqual(analyze("Robust standard errors — ١٢ مشاركًا؛ p < .001.").findings, [])
    def test_quote(self): self.assertEqual(analyze("ورد «احصائية» في الاقتباس.").findings, [])
    def test_stat_change(self): self.assertIn("statistic", changed("p = .202", "p = .020"))
    def test_citation_change(self): self.assertIn("citation", changed("(Smith, 2024)", "(Jones, 2024)"))
    def test_unchanged(self): self.assertNotIn("number", changed("بلغ N = 45.", "كان N = 45."))
    def test_spin(self): self.assertEqual(first("ثبت تكافؤ المجموعتين").severity, Severity.REVIEW)
    def test_mode(self): self.assertEqual(analyze("proved equivalence", mode="editorial").findings, [])
    def test_lang(self): self.assertEqual(analyze("The results shows a difference.", lang="ar").findings, [])
    def test_quote_change(self): self.assertIn("quote", changed("«النص»", "«نص»"))
    def test_url_change(self): self.assertIn("url", changed("https://example.org/a", "https://example.org/b"))


if __name__ == "__main__":
    unittest.main()

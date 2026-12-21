"""Academic Integrity Guard: protected values, meaning markers and value binding."""
import unittest

from humanizer_academic.api import compare, fix
from humanizer_academic.engines.integrity import compare as icompare

ORIG = ("أظهرت النتائج فروقًا دالة لصالح المجموعة التجريبية (M = 4.10, SD = 0.62) مقارنة بالضابطة (M = 3.20, SD = 0.71). "
        "لم تظهر فروق في التطبيق القبلي (العمري، 2020). قد يرتبط ذلك بمدة البرنامج.\n"
        "The intervention was associated with higher scores, t(58) = 5.21, p < .001, d = 1.35. "
        "See Table 2 and https://doi.org/10.1234/abc.")


def cats(original, edited, terms=None):
    res, _ = icompare(original, edited, terms)
    return {c["category"] for c in res["changes"]} | {m["category"] for m in res["moved"]}


class Guard(unittest.TestCase):
    def test_identical(self):
        res, f = icompare(ORIG, ORIG)
        self.assertEqual(res["changes"], [])
        self.assertFalse(res["requires_author_approval"])

    def test_style_only_edit_not_flagged(self):
        edited = ORIG.replace("قد يرتبط ذلك بمدة البرنامج.", "قد يرتبط هذا بطول مدة البرنامج.")
        self.assertEqual(cats(ORIG, edited), set())

    def test_number_change(self):
        self.assertIn("number", cats(ORIG, ORIG.replace("SD = 0.62", "SD = 0.26")))

    def test_statistic_change(self):
        self.assertIn("statistic", cats(ORIG, ORIG.replace("p < .001", "p < .01")))

    def test_citation_change(self):
        self.assertIn("citation", cats(ORIG, ORIG.replace("(العمري، 2020)", "(العمري، 2021)")))

    def test_url_doi_change(self):
        c = cats(ORIG, ORIG.replace("10.1234/abc", "10.1234/abd"))
        self.assertTrue({"url", "doi"} & c)

    def test_negation_removed(self):
        self.assertIn("negation", cats(ORIG, ORIG.replace("لم تظهر فروق", "ظهرت فروق")))

    def test_hedge_removed(self):
        self.assertIn("hedging", cats(ORIG, ORIG.replace("قد يرتبط ذلك", "يرتبط ذلك")))

    def test_causal_added(self):
        self.assertIn("causal", cats(ORIG, ORIG.replace("was associated with", "caused")))

    def test_direction_flipped(self):
        self.assertIn("direction", cats(ORIG, ORIG.replace("higher scores", "lower scores")))

    def test_swapped_values_detected(self):
        swapped = ORIG.replace("(M = 4.10, SD = 0.62)", "(M = 3.20, SD = 0.71)", 1).replace(
            "بالضابطة (M = 3.20, SD = 0.71)", "بالضابطة (M = 4.10, SD = 0.62)")
        self.assertIn("value_order", cats(ORIG, swapped))

    def test_swap_detected_alongside_other_number_change(self):
        a = "A scored higher (M = 4.10, SD = 0.62) than B (M = 3.20, SD = 0.71), p < .001."
        b = "A scored higher (M = 3.20, SD = 0.71) than B (M = 4.10, SD = 0.62), p < .01."
        self.assertTrue({"value_order", "statistic"} <= cats(a, b))

    def test_value_moved_between_sentences(self):
        a = "Group A scored 4.10 on the test. Group B scored 3.20 on the test."
        b = "Group A scored 3.20 on the test. Group B scored 4.10 on the test."
        self.assertIn("value_moved", cats(a, b))

    def test_format_only_number_change_is_style(self):
        res, _ = icompare("بلغ العدد ٤٥ مشاركًا.", "بلغ العدد 45 مشاركًا.")
        self.assertEqual([(c["category"], c["severity"]) for c in res["changes"]], [("number_format", "style")])

    def test_sentence_with_facts_deleted(self):
        edited = ORIG.replace("لم تظهر فروق في التطبيق القبلي (العمري، 2020). ", "")
        res, _ = icompare(ORIG, edited)
        self.assertIn(("sentence_removed", "error"), {(c["category"], c["severity"]) for c in res["changes"]})

    def test_protected_term(self):
        self.assertIn("term", cats("نستخدم التغذية الراجعة التكيفية هنا.", "نستخدم التغذية الراجعة هنا.", ["التغذية الراجعة التكيفية"]))

    def test_report_object(self):
        rep = compare(ORIG, ORIG.replace("5.21", "5.12"))
        self.assertTrue(rep.integrity["requires_author_approval"])
        self.assertTrue(rep.findings)

    def test_autofix_never_changes_protected_content(self):
        text = "تم إستخدام الاختبار الى نهاية الدراسه، t(20) = 2.1, p = .049 (Smith, 2020). ورد «احصائية» هنا."
        fixed, log = fix(text)
        self.assertIn("«احصائية»", fixed)
        self.assertEqual({c["rule_id"] for c in log}, {"AR_HAMZA_WASL", "AR_HAMZA_QATA", "AR_TAA_MARBUTA_DEFINITE"})
        res, _ = icompare(text, fixed)
        self.assertFalse({"number", "statistic", "citation", "quote"} & {c["category"] for c in res["changes"]})


if __name__ == "__main__":
    unittest.main()

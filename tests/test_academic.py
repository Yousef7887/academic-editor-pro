"""Academic Research Engine and APA mechanics."""
import unittest

from humanizer_academic.api import analyze
from humanizer_academic.engines import academic as A
from tests._helpers import ids

DOC = """Feedback improves revision (Smith & Lee, 2019; Park, 2021). Hattie and Timperley (2007) reviewed models.
وأكدت دراسة العمري (2020) ذلك، كما في (الحربي، 2018، ص. 4).

## References

Hattie, J., & Timperley, H. (2007). The power of feedback. Review of Educational Research, 77(1), 81-112.
Smith, A., & Lee, B. (2019). Title of the article. Journal, 3(2), 1-9.
Park, C. (2022). Another title. Journal, 1(1), 1-2.
Unused, D. (2015). Never cited. Journal, 1(1), 1-2.
العمري، أحمد. (2020). عنوان الدراسة. مجلة التربية، 4(2)، 1-10.
الحربي، سارة. (2018). عنوان آخر. مجلة البحوث، 2(1)، 5-20.
"""


class Citations(unittest.TestCase):
    def test_extract(self):
        c = {(x["surname"], x["year"]) for x in A.extract_citations(DOC, DOC.index("## References"))}
        self.assertTrue({("Smith", "2019"), ("Park", "2021"), ("Hattie", "2007"), ("العمري", "2020"), ("الحربي", "2018")} <= c)

    def test_crosscheck(self):
        f, notes = A.citation_crosscheck(DOC)
        got = {(x.rule_id, x.data["surname"], x.data["year"]) for x in f}
        self.assertIn(("CITATION_YEAR_MISMATCH", "Park", "2021"), got)
        self.assertIn(("REFERENCE_NOT_CITED", "Unused", "2015"), got)
        self.assertNotIn(("REFERENCE_NOT_CITED", "Smith", "2019"), got)
        self.assertFalse(any(x[1] in ("العمري", "الحربي") for x in got))

    def test_no_reference_section(self):
        f, notes = A.citation_crosscheck("Feedback helps (Smith, 2019).")
        self.assertEqual(f, [])
        self.assertIn("skipped", notes[0])

    def test_statistics_not_mistaken_for_citations(self):
        self.assertEqual(A.extract_citations("(M = 2019, SD = 3) and (p = .02, n = 2020)"), [])


class Claims(unittest.TestCase):
    def test_causal_in_correlational(self):
        t = "This correlational study surveyed teachers. Workload caused burnout among teachers."
        self.assertIn("CLAIM_CAUSAL_IN_CORRELATIONAL", ids(analyze(t).findings))

    def test_causal_allowed_in_experiment(self):
        t = "This randomized experiment assigned classes. The intervention caused higher scores."
        self.assertNotIn("CLAIM_CAUSAL_IN_CORRELATIONAL", ids(analyze(t).findings))

    def test_significance_mismatch(self):
        self.assertIn("CLAIM_SIGNIFICANCE_MISMATCH", ids(analyze("The difference was significant, p = .21.").findings))
        self.assertIn("CLAIM_SIGNIFICANCE_MISMATCH", ids(analyze("لم تظهر فروق دالة إحصائيًا (p = .01).").findings))
        self.assertNotIn("CLAIM_SIGNIFICANCE_MISMATCH", ids(analyze("The difference was not significant, p = .21.").findings))

    def test_null_equivalence(self):
        self.assertIn("CLAIM_EQUIVALENCE_FROM_NULL", ids(analyze("ثبت تكافؤ المجموعتين").findings))


class APA(unittest.TestCase):
    def test_apa_rules_in_audit(self):
        t = "As shown (Smith 2020), and Smith & Lee (2019) agree; p = .000; r = 0.45."
        got = ids(analyze(t).findings)
        self.assertTrue({"APA_CITATION_NO_COMMA", "APA_AMPERSAND_NARRATIVE", "STAT_P_ZERO", "STAT_LEADING_ZERO"} <= got)

    def test_mode_filters(self):
        t = "مما لا شك فيه أن p = .000"
        self.assertEqual(ids(analyze(t, mode="statistics").findings), {"STAT_P_ZERO"})
        self.assertNotIn("STAT_P_ZERO", ids(analyze(t, mode="editorial").findings))


if __name__ == "__main__":
    unittest.main()

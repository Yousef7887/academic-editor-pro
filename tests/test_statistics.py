"""Statistical Consistency Engine: distributions against published critical values, and statcheck logic."""
import unittest

from humanizer_academic import distributions as D
from humanizer_academic.engines import statistics as S
from tests._helpers import ids


class Distributions(unittest.TestCase):
    # Two-tailed .05 critical values from standard tables.
    def test_t_critical(self):
        for df, t in [(1, 12.706), (5, 2.571), (10, 2.228), (30, 2.042), (120, 1.980)]:
            with self.subTest(df=df):
                self.assertAlmostEqual(D.p_t(t, df), 0.05, delta=0.0006)

    def test_f_critical(self):
        for d1, d2, f in [(1, 10, 4.965), (2, 20, 3.493), (3, 60, 2.758)]:
            with self.subTest(d1=d1, d2=d2):
                self.assertAlmostEqual(D.p_f(f, d1, d2), 0.05, delta=0.0006)

    def test_chi2_critical(self):
        for df, x in [(1, 3.841), (2, 5.991), (5, 11.070), (10, 18.307)]:
            with self.subTest(df=df):
                self.assertAlmostEqual(D.p_chi2(x, df), 0.05, delta=0.0005)

    def test_z_and_r(self):
        self.assertAlmostEqual(D.p_z(1.96), 0.05, delta=0.0005)
        self.assertAlmostEqual(D.p_z(2.576), 0.01, delta=0.0002)
        self.assertAlmostEqual(D.p_r(0.444, 18), 0.05, delta=0.001)  # r critical, df = 18


class StatCheck(unittest.TestCase):
    def test_consistent_reports_are_silent(self):
        for s in ["t(28) = 2.20, p = .036", "F(1, 10) = 4.96, p = .050", "r(40) = .45, p = .003",
                  "χ2(1, N = 100) = 3.84, p = .050", "z = 1.96, p = .050", "t(28) = 4.20, p < .001"]:
            with self.subTest(s=s):
                self.assertEqual(S.run(s), [])

    def test_rounding_tolerance(self):
        # t = 2.05 could be 2.045..2.055 -> p in about [.049, .051]; reported .05 is consistent.
        self.assertEqual(S.run("t(40) = 2.02, p = .05"), [])

    def test_inconsistent_same_decision(self):
        self.assertEqual(ids(S.run("t(28) = 2.20, p = .004")), {"STATCHECK_INCONSISTENT"})

    def test_decision_error(self):
        self.assertEqual(ids(S.run("r(40) = .45, p = .30")), {"STATCHECK_DECISION_ERROR"})
        self.assertEqual(ids(S.run("t(28) = 1.20, p < .05")), {"STATCHECK_DECISION_ERROR"})

    def test_one_tailed_sentence(self):
        self.assertEqual(S.run("A one-tailed test gave t(28) = 1.80, p = .041."), [])
        self.assertTrue(S.run("A test gave t(28) = 1.80, p = .041."))

    def test_arabic_notation_and_digits(self):
        self.assertEqual(S.run("ت(٢٨) = ٢٫٢٠، p = .036"), [])
        self.assertTrue(S.run("ف(1، 10) = 4.96، p = .001"))

    def test_ci_excludes_estimate(self):
        self.assertEqual(ids(S.run("M = 3.2, 95% CI [3.5, 4.0]")), {"STAT_CI_EXCLUDES_ESTIMATE"})
        self.assertEqual(S.run("d = 0.45, 95% CI [0.10, 0.80]"), [])

    def test_group_sizes(self):
        self.assertEqual(ids(S.run("Participants (N = 45) were split: n = 20 and n = 20.")), {"STAT_N_SUM_MISMATCH"})
        self.assertEqual(S.run("Participants (N = 45) were split: n = 20 and n = 25."), [])


if __name__ == "__main__":
    unittest.main()

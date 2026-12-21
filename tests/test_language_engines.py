"""Arabic and English engines on realistic (invented) sentences, including texts that must stay clean."""
import unittest

from humanizer_academic.api import analyze, fix
from humanizer_academic.models import Severity
from tests._helpers import ids

CLEAN_AR = (
    "هدفت الدراسة إلى الكشف عن أثر التغذية الراجعة التكيفية في تحسين الكتابة الأكاديمية، حيث طُبق البرنامج "
    "مدة ستة أسابيع. وقد تم تحليل البيانات باستخدام اختبار (ت) للعينات المترابطة، إذ أظهرت النتائج وجود فروق "
    "ذات دلالة إحصائية لصالح القياس البعدي، مما يشير إلى إمكانية توظيف البرنامج في ضوء محدودية حجم العينة. "
    "كما أوصت الدراسة بإجراء دراسات مماثلة على عينات أكبر، فيما يتعلق بالمراحل الدراسية الأخرى."
)
CLEAN_EN = (
    "We used robust standard errors to account for clustering. The framework enhances transparency, and the "
    "effect was statistically significant. These findings suggest that adaptive feedback may support revision. "
    "We delve into three limitations below. The data are available on request."
)


def blocking(findings):
    return [f for f in findings if f.severity in (Severity.ERROR, Severity.REVIEW)]


class CleanTexts(unittest.TestCase):
    def test_clean_arabic_has_no_errors_or_reviews(self):
        self.assertEqual(blocking(analyze(CLEAN_AR).findings), [])

    def test_legitimate_arabic_connectors_never_flagged(self):
        txt = "حيث إن الأداة صادقة، وإذ تبين ذلك، كما تم التحقق مما سبق في ضوء المعايير."
        self.assertEqual(analyze(txt).findings, [])

    def test_clean_english_has_no_errors_or_reviews(self):
        self.assertEqual(blocking(analyze(CLEAN_EN).findings), [])

    def test_academic_vocabulary_not_blacklisted(self):
        for w in ["robust", "significant", "framework", "enhance", "delve", "crucial", "comprehensive", "leverage"]:
            with self.subTest(word=w):
                self.assertEqual(analyze(f"The {w} approach was used.").findings, [])


class ArabicEngine(unittest.TestCase):
    def test_hamza_qata_with_proclitics(self):
        f = analyze("وللاحصاء أهمية، وبالاجراءات المتبعة.").findings
        self.assertEqual({x.rule_id for x in f}, {"AR_HAMZA_QATA"})
        self.assertIn("وللإحصاء", f[0].suggestions)

    def test_wasl_vs_present_tense(self):
        self.assertIn("AR_HAMZA_WASL", ids(analyze("تم إستخدام المقياس").findings))
        self.assertEqual(analyze("أستخدم المقياس وأستنتج النتائج").findings, [])

    def test_kana_and_inna(self):
        self.assertIn("AR_KANA_NOUN_CASE", ids(analyze("كان المشاركين متحمسين").findings))
        self.assertIn("AR_INNA_NOUN_CASE", ids(analyze("لاحظ أن المتعلمون تحسنوا").findings))
        self.assertNotIn("AR_KANA_NOUN_CASE", ids(analyze("كان المشاركون متحمسين").findings))

    def test_five_verbs_exceptions(self):
        self.assertEqual(analyze("لن يكون الأثر كبيرًا").findings, [])
        self.assertIn("AR_VERB_FIVE_FORMS", ids(analyze("لن يتمكنون من الحضور").findings))

    def test_taa_marbuta_suggestion(self):
        f = [x for x in analyze("والتغذيه الراجعه").findings if x.rule_id == "AR_TAA_MARBUTA_DEFINITE"]
        self.assertEqual([x.suggestions[0] for x in f], ["والتغذية", "الراجعة"])

    def test_sawfa_lan_suggestion_keeps_connector(self):
        cases = {"سوف لن": "لن", "وسوف لن": "ولن", "فسوف لن": "فلن", "وسوف  لن": "ولن"}
        for wrong, right in cases.items():
            with self.subTest(fragment=wrong):
                txt = f"{wrong} يؤثر ذلك في النتائج."
                f = [x for x in analyze(txt).findings if x.rule_id == "AR_SAWFA_LAN"]
                self.assertEqual([(x.fragment, x.suggestions, x.severity) for x in f], [(wrong, [right], Severity.ERROR)])
                self.assertEqual(txt[: f[0].start] + f[0].suggestions[0] + txt[f[0].end:], f"{right} يؤثر ذلك في النتائج.")

    def test_sawfa_lan_is_suggestion_only(self):
        for txt in ("سوف لن يؤثر ذلك.", "وسوف لن يؤثر ذلك.", "فسوف لن يؤثر ذلك."):
            with self.subTest(text=txt):
                self.assertEqual(fix(txt)[0], txt)

    def test_variant_is_not_error(self):
        f = analyze("تحمل المسئولية").findings
        self.assertEqual([(x.rule_id, x.severity) for x in f], [("AR_HAMZA_VARIANT", Severity.VARIANT)])

    def test_digit_mixing_is_variant(self):
        f = analyze("بلغ عدد المشاركين ٤٥ مشاركًا، منهم 20 معلمًا.").findings
        self.assertIn(("AR_DIGITS_MIXED", Severity.VARIANT), {(x.rule_id, x.severity) for x in f})

    def test_quotations_are_protected(self):
        self.assertEqual(analyze("ورد «احصائية وإستخدام» في الاقتباس.").findings, [])

    def test_lang_filter(self):
        self.assertEqual(analyze("The results shows a difference.", lang="ar").findings, [])


class EnglishEngine(unittest.TestCase):
    def test_agreement(self):
        self.assertIn("EN_AGREEMENT_PLURAL_SUBJECT", ids(analyze("The findings indicates a trend.").findings))

    def test_articles_with_acronyms_and_exceptions(self):
        self.assertEqual(analyze("an SD of 1.2, a university, an hour, a one-way ANOVA, a user").findings, [])
        self.assertIn("EN_ARTICLE_A_VOWEL", ids(analyze("This is a important result.").findings))

    def test_spelling_mixed(self):
        f = analyze("We analyzed behavior data. Later we analysed it again and analyzed more.").findings
        self.assertEqual([(x.rule_id, x.fragment) for x in f if x.rule_id == "EN_SPELLING_MIXED"], [("EN_SPELLING_MIXED", "analysed")])

    def test_single_convention_is_silent(self):
        self.assertEqual(analyze("We analysed behaviour and colour.").findings, [])


if __name__ == "__main__":
    unittest.main()

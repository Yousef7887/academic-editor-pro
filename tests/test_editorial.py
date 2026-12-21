"""Editorial notes (pattern, repetition, reference clarity) and the edit-safety cases of editing mode.

Every text here is synthetic and written for these tests; none comes from a thesis or participant data.
"""
import unittest

from humanizer_academic import api
from humanizer_academic.engines import editorial
from tests._helpers import ids

# In each pair the demonstrative has one possible antecedent, stated in the sentence just before it
# (the length of the programme), and the clearer version names exactly that antecedent. Note that a
# clean `compare` shows only that no protected element changed (numbers, citations, negation,
# hedging, ...); it does not show that the meaning is the same. That is why the pairs are built so
# that the referent is unambiguous, and why SKILL.md still asks the researcher to approve edits.
EN_ORIGINAL = (
    "Participants were 42 students (Lee, 2021). The programme ran for six weeks. This gives enough time for practice. "
    "Scores did not improve in the control group, and the gain may reflect practice."
)
EN_CLEARER = (
    "Participants were 42 students (Lee, 2021). The programme ran for six weeks. This six-week period gives enough time for practice. "
    "Scores did not improve in the control group, and the gain may reflect practice."
)
AR_ORIGINAL = (
    "شارك في البرنامج 42 طالبًا (العلي، 2021). واستمر البرنامج ستة أسابيع. وهذا يتيح وقتًا كافيًا للتدريب. "
    "ولم تتحسن درجات المجموعة الضابطة، وقد يعكس التحسن أثر التدريب."
)
AR_CLEARER = (
    "شارك في البرنامج 42 طالبًا (العلي، 2021). واستمر البرنامج ستة أسابيع. وهذه المدة تتيح وقتًا كافيًا للتدريب. "
    "ولم تتحسن درجات المجموعة الضابطة، وقد يعكس التحسن أثر التدريب."
)


class EditorialNotes(unittest.TestCase):
    def test_unclear_reference_en_and_ar(self):
        self.assertIn("EDIT_UNCLEAR_REFERENCE", ids(api.editorial_notes(EN_ORIGINAL)))
        self.assertIn("EDIT_UNCLEAR_REFERENCE", ids(api.editorial_notes(AR_ORIGINAL)))
        self.assertNotIn("EDIT_UNCLEAR_REFERENCE", ids(api.editorial_notes(EN_CLEARER)))
        self.assertNotIn("EDIT_UNCLEAR_REFERENCE", ids(api.editorial_notes(AR_CLEARER)))

    def test_arabic_idioms_not_flagged(self):
        text = "طُبّق المقياس مرتين. ذلك أن الطلبة احتاجوا وقتًا أطول. هذا وقد أُعيد التطبيق بعد أسبوع."
        self.assertNotIn("EDIT_UNCLEAR_REFERENCE", ids(api.editorial_notes(text)))

    def test_english_it_idiom_not_flagged(self):
        self.assertNotIn("EDIT_UNCLEAR_REFERENCE", ids(api.editorial_notes("Scores rose. It is possible that practice helped.")))

    def test_vague_this_rule_not_reported_twice(self):
        self.assertNotIn("EDIT_UNCLEAR_REFERENCE", ids(api.editorial_notes("Scores rose. This shows the effect.")))

    def test_repeated_openers(self):
        en = "The study used a pretest. The study used a posttest. The study used an interview."
        ar = "استخدمت الدراسة اختبارًا قبليًا. استخدمت الدراسة اختبارًا بعديًا. استخدمت الدراسة مقابلة."
        self.assertIn("EDIT_REPEATED_OPENER", ids(api.editorial_notes(en)))
        self.assertIn("EDIT_REPEATED_OPENER", ids(api.editorial_notes(ar)))

    def test_repeated_word_within_paragraph_only(self):
        same_para = "Feedback quality matters. Feedback timing matters too. Detailed feedback helped weaker writers."
        self.assertIn("EDIT_REPEATED_WORD", ids(api.editorial_notes(same_para)))
        split = "Feedback quality matters here.\n\nTiming matters too.\n\nDetailed feedback helped. Later feedback helped less."
        self.assertNotIn("EDIT_REPEATED_WORD", ids(api.editorial_notes(split)))

    def test_mixed_self_reference(self):
        self.assertIn("EDIT_SELF_REFERENCE_MIXED", ids(api.editorial_notes("We scored the essays. The researcher checked them twice.")))
        self.assertIn("EDIT_SELF_REFERENCE_MIXED", ids(api.editorial_notes("لاحظنا تحسنًا واضحًا. ويرى الباحث أن التحسن محدود.")))

    def test_pattern_shift(self):
        short = "Scores rose. Gains held. Effects were small."
        long_ = ("The second cohort, which met on weekday evenings after a full working day and with fewer contact hours overall, "
                 "showed a slower but steadier increase in the quality of argument across all three drafts that were collected. "
                 "Their tutors, who had been trained in the same protocol, reported that the written comments were read more carefully.")
        text = "\n\n".join([short, short.replace("rose", "fell"), short.replace("held", "faded"), long_, short.replace("small", "modest")])
        self.assertIn("EDIT_PATTERN_SHIFT", ids(api.editorial_notes(text)))

    def test_notes_are_not_ai_evidence_and_never_rewrite(self):
        notes = api.editorial_notes(EN_ORIGINAL) + api.editorial_notes(AR_ORIGINAL)
        self.assertTrue(notes)
        for f in notes:
            self.assertEqual(f.severity.value, "style")
            self.assertEqual(f.suggestions, [])
            self.assertTrue(f.data["not_ai_evidence"])
            self.assertFalse(f.data["auto_rewrite"])
            self.assertIn("not evidence of AI", f.message)
            self.assertIn("ليست دليلًا على الكتابة بالذكاء الاصطناعي", f.message_ar)
        fixed, log = api.fix(EN_ORIGINAL)
        self.assertEqual(fixed, EN_ORIGINAL)
        self.assertEqual(log, [])

    def test_protected_spans_ignored(self):
        # Repetition inside a quotation is the source's wording, not the author's.
        text = 'As noted, “feedback feedback feedback matters” (Lee, 2021, p. 4).'
        self.assertNotIn("EDIT_REPEATED_WORD", ids(api.editorial_notes(text)))

    def test_modes(self):
        self.assertIn("EDIT_UNCLEAR_REFERENCE", ids(api.analyze(EN_ORIGINAL, mode="deep").findings))
        self.assertIn("EDIT_UNCLEAR_REFERENCE", ids(api.analyze(EN_ORIGINAL, mode="voice").findings))
        # The default audit mode is unchanged.
        self.assertNotIn("EDIT_UNCLEAR_REFERENCE", ids(api.analyze(EN_ORIGINAL, mode="audit").findings))

    def test_engine_language_explicit(self):
        self.assertEqual(editorial.run("", "en"), [])


class EditSafety(unittest.TestCase):
    """The existing Integrity Guard (`compare`) is the safety check for editing mode."""

    def test_unchanged_text(self):
        for t in (EN_ORIGINAL, AR_ORIGINAL):
            rep = api.compare(t, t)
            self.assertFalse(rep.integrity["requires_author_approval"])
            self.assertEqual(rep.integrity["changes"], [])

    def test_clarity_edit_without_meaning_change_needs_no_approval(self):
        for a, b in ((EN_ORIGINAL, EN_CLEARER), (AR_ORIGINAL, AR_CLEARER)):
            rep = api.compare(a, b)
            self.assertFalse(rep.integrity["requires_author_approval"], rep.integrity["summary"])
            self.assertGreater(rep.integrity["sentences_original"], rep.integrity["sentences_unchanged"])

    def test_changed_number_flagged_for_review(self):
        for a, b in ((EN_ORIGINAL, EN_CLEARER.replace("42", "24")), (AR_ORIGINAL, AR_CLEARER.replace("42", "24"))):
            rep = api.compare(a, b)
            self.assertTrue(rep.integrity["requires_author_approval"])
            self.assertIn("number", rep.integrity["summary"])

    def test_dropped_negation_flagged_for_review(self):
        cases = ((EN_ORIGINAL, EN_CLEARER.replace("did not improve", "improved")),
                 (AR_ORIGINAL, AR_CLEARER.replace("ولم تتحسن", "وتحسنت")))
        for a, b in cases:
            rep = api.compare(a, b)
            self.assertTrue(rep.integrity["requires_author_approval"])
            self.assertIn("negation", rep.integrity["summary"])


if __name__ == "__main__":
    unittest.main()

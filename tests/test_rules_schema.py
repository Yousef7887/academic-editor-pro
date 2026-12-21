"""Every declarative rule compiles, has unique id, and passes its own positive/negative examples."""
import unittest

from humanizer_academic.models import Severity
from humanizer_academic.rules import load_rules
from humanizer_academic.text import mask, protected_spans
from tests._helpers import ROOT  # noqa: F401


def run_rule(rule, text):
    kinds = {"quote", "url", "doi", "code"} if rule.scan_protected else None
    return rule.run(text, mask(text, protected_spans(text, kinds)))


class RuleSchema(unittest.TestCase):
    def test_rules_load_and_unique(self):
        rules = load_rules()
        self.assertGreater(len(rules), 40)
        self.assertEqual(len({r.id for r in rules}), len(rules))

    def test_required_fields(self):
        for r in load_rules():
            with self.subTest(rule=r.id):
                self.assertTrue(r.message)
                self.assertIsInstance(r.severity, Severity)
                self.assertTrue(r.pattern or r.words)
                self.assertTrue(r.examples_bad, "every rule needs at least one positive example")
                self.assertTrue(r.examples_good, "every rule needs at least one negative example")
                self.assertIsNotNone(r.regex)  # compiles

    def test_autofix_rules_are_errors_with_suggestions(self):
        for r in load_rules():
            if r.autofix:
                with self.subTest(rule=r.id):
                    self.assertEqual(r.severity, Severity.ERROR)
                    self.assertTrue(r.suggest or r.suggest_final_taa)

    def test_examples_bad_fire(self):
        for r in load_rules():
            for ex in r.examples_bad:
                with self.subTest(rule=r.id, example=ex):
                    self.assertTrue(run_rule(r, ex), f"{r.id} did not fire on: {ex}")

    def test_examples_good_silent(self):
        for r in load_rules():
            for ex in r.examples_good:
                with self.subTest(rule=r.id, example=ex):
                    self.assertFalse(run_rule(r, ex), f"{r.id} fired on a correct example: {ex}")


if __name__ == "__main__":
    unittest.main()

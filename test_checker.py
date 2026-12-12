import unittest

from checker import EXAMPLES, POLICY, check


class CheckerTests(unittest.TestCase):
    def test_examples(self):
        expected = {
            "supported": ["supported"],
            "unsupported": ["unsupported"],
            "mixed": ["supported", "unsupported"],
            "contradiction": ["contradicted"],
            "off topic": ["unsupported"],
        }
        for name, verdicts in expected.items():
            with self.subTest(name=name):
                results = check(POLICY, EXAMPLES[name])
                self.assertEqual([r["verdict"] for r in results], verdicts)

    def test_conditions_and_amounts_matter(self):
        answer = ("You can return items within 30 days. "
                  "You can return unopened items within 60 days.")
        self.assertEqual([r["verdict"] for r in check(POLICY, answer)],
                         ["unsupported", "unsupported"])

    def test_evidence_and_negation(self):
        result = check(POLICY, "You can't return unopened items within 30 days.")[0]
        self.assertEqual(result["verdict"], "contradicted")
        self.assertEqual(result["evidence"], ["You can return unopened items within 30 days."])

    def test_paraphrase_preserves_original_quote(self):
        result = check(POLICY, EXAMPLES["supported"])[0]
        self.assertEqual(result["evidence"], ["Return shipping is free."])

    def test_conflicting_policy(self):
        result = check("Pickup is free. Pickup is not free.", "Pickup is free.")[0]
        self.assertEqual(result["verdict"], "ambiguous")
        self.assertEqual(len(result["evidence"]), 2)

    def test_empty_inputs(self):
        self.assertEqual(check(POLICY, ""), [])
        self.assertEqual(check("", "Pickup is free.")[0]["verdict"], "unsupported")

    def test_shared_condition(self):
        policy = "If you are a member, shipping is free and pickup is free."
        self.assertEqual(check(policy, "Pickup is free.")[0]["verdict"], "unsupported")
        self.assertEqual(check(policy, policy)[0]["verdict"], "supported")

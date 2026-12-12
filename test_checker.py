import unittest

from checker import check, report
from examples import EXAMPLES, POLICY, RECEIPT


class CheckerTests(unittest.TestCase):
    def test_examples(self):
        expected = {
            "supported": ["supported", "supported"],
            "unsupported": ["unsupported"],
            "mixed": ["supported", "unsupported"],
            "contradiction": ["contradicted", "contradicted"],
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

    def test_fixed_fee(self):
        row = check("The fee is $5.", "The fee is $50.")[0]
        self.assertEqual(row["verdict"], "contradicted")
        self.assertEqual(row["evidence"], ["The fee is $5."])

    def test_same_amount_different_precision(self):
        result = report("The fee is $5.", "The fee is $5.00.", ["The fee is $5."])
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["grounding_percent"], 100)

    def test_different_units(self):
        row = check("The wait is 2 days.", "The wait is 48 hours.")[0]
        self.assertEqual(row["verdict"], "unsupported")

    def test_different_subjects(self):
        row = check("The fee is $5.", "The deposit is $10.")[0]
        self.assertEqual(row["verdict"], "unsupported")

    def test_required_fact_missing_despite_full_grounding(self):
        result = report(POLICY, "Return shipping is free.", [RECEIPT])
        self.assertEqual(result["missing"], [RECEIPT])
        self.assertEqual(result["grounding_percent"], 100)

    def test_negated_requirement_does_not_count(self):
        result = report(POLICY, "A receipt is not required.", [RECEIPT])
        self.assertEqual(result["missing"], [RECEIPT])

    def test_required_fact_present(self):
        self.assertEqual(report(POLICY, EXAMPLES["supported"], [RECEIPT])["missing"], [])

    def test_mixed_rate(self):
        self.assertEqual(report(POLICY, EXAMPLES["mixed"])["grounding_percent"], 50)

    def test_no_claims_have_no_score(self):
        self.assertIsNone(report(POLICY, "")["grounding_percent"])

    def test_introductory_condition(self):
        policy = "For members, shipping is free and pickup is free."
        self.assertEqual(check(policy, "Pickup is free.")[0]["verdict"], "unsupported")

    def test_conflicting_durations(self):
        policy = "The wait is 2 days. The wait is 3 days."
        self.assertEqual(check(policy, "The wait is 2 days.")[0]["verdict"], "ambiguous")

    def test_overlap_is_not_evidence(self):
        row = check(POLICY, "You can return items within 30 days.")[0]
        self.assertEqual(row["related"], "You can return unopened items within 30 days.")
        self.assertEqual(row["evidence"], [])

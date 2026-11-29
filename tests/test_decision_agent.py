import unittest
from pathlib import Path

from agents.decision_agent import DecisionAgent


def results(
    defects, vulnerabilities, status="completed", unsupported=(), calls=()
):
    def rows(key, values):
        return [
            {"file": "a.c", "start_line": i + 1, "end_line": i + 1, key: value}
            for i, value in enumerate(values)
        ]

    quality = {
        "status": status,
        "repository": "r",
        "functions": rows("defect_probability", defects),
    }
    security = {
        "status": "completed",
        "unsupported_files": list(unsupported),
        "functions": rows("vulnerability_probability", vulnerabilities),
    }
    for row in security["functions"]:
        row["dangerous_calls"] = list(calls)
    return quality, security


class TestDecisionAgent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agent = DecisionAgent()

    def decide(self, *args, **kwargs):
        return self.agent.analyze(*results(*args, **kwargs))["decision"]

    def test_low_risk_passes(self):
        self.assertEqual(self.decide([.02, .05], [.05, .08]), "PASS")

    def test_high_risk_blocks(self):
        self.assertEqual(self.decide([.95] * 4, [.99] * 4), "BLOCK")

    def test_rules_explain_the_decision(self):
        self.assertTrue(self.agent.analyze(*results([.9], [.95]))["rules"])

    def test_incomplete_analysis_never_passes(self):
        for status in ("partial", "failed"):
            self.assertEqual(self.decide([.0], [.0], status=status), "NOT_READY")
        for quality, security in ((None, {}), ({"status": "completed"}, None)):
            result = self.agent.analyze(quality, security)
            self.assertEqual(result["decision"], "NOT_READY")

    def test_invalid_probabilities_never_pass(self):
        for value in (None, float("nan"), -1, 2, "0.1"):
            self.assertEqual(self.decide([value], [.1]), "NOT_READY")

    def test_mismatched_functions_never_pass(self):
        self.assertEqual(self.decide([.1, .1], [.1]), "NOT_READY")
        self.assertEqual(self.decide([], []), "NOT_READY")

    def test_unsupported_code_requires_review(self):
        self.assertEqual(
            self.decide([.02, .05], [.05, .08], unsupported=["x.py"]), "REVIEW"
        )

    def test_one_risky_function_blocks_the_repository(self):
        result = self.agent.analyze(*results([.02, .95, .02], [.05, .99, .05]))
        self.assertEqual(result["decision"], "BLOCK")
        self.assertEqual(result["deciding_function"]["start_line"], 2)

    def test_dangerous_calls_harden_the_verdict_by_one_step(self):
        self.assertEqual(self.decide([.02], [.05], calls=["strcpy"]), "REVIEW")
        self.assertEqual(self.decide([.6], [.5]), "REVIEW")
        self.assertEqual(self.decide([.6], [.5], calls=["strcpy"]), "BLOCK")
        self.assertEqual(self.decide([.95], [.99], calls=["strcpy"]), "BLOCK")

    def test_missing_model(self):
        with self.assertRaises(FileNotFoundError):
            DecisionAgent(Path("absent.joblib"))


if __name__ == "__main__":
    unittest.main()

import unittest
from pathlib import Path

import joblib
import pandas as pd

from agents.quality_agent import QualityAgent
from analysis.kc1_metrics import compute_kc1_metrics
from config import KC1_DATASET, QUALITY_MODEL
from tests.helpers import SAFE, VULNERABLE, scan_of


class TestQualityAgent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agent = QualityAgent()

    def test_agent_matches_the_trained_model(self):
        frame = pd.read_csv(KC1_DATASET).head(20).drop(columns="defects")
        model = joblib.load(QUALITY_MODEL)["model"]
        expected = model.predict_proba(frame.astype(float))[:, 1]
        actual = self.agent.predict(frame.to_dict("records"))
        for a, b in zip(actual, expected):
            self.assertAlmostEqual(a, b)

    def test_repository_result_uses_random_forest(self):
        result = self.agent.analyze(scan_of(SAFE + VULNERABLE))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(len(result["functions"]), 2)
        self.assertEqual(
            result["defect_probability"],
            max(f["defect_probability"] for f in result["functions"]),
        )

    def test_invalid_metrics_are_rejected(self):
        metrics = compute_kc1_metrics(SAFE)
        for bad in ("invalide", float("nan")):
            with self.assertRaises(ValueError):
                self.agent.predict([{**metrics, "loc": bad}])
        metrics.pop("loc")
        with self.assertRaises(ValueError):
            self.agent.predict([metrics])

    def test_missing_model(self):
        with self.assertRaises(FileNotFoundError):
            QualityAgent(Path("absent.joblib"))


if __name__ == "__main__":
    unittest.main()

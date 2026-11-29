import json
import unittest

from jsonschema import Draft202012Validator, ValidationError

from agents.decision_agent import DecisionAgent
from agents.quality_agent import QualityAgent
from orchestrator import SCHEMAS, validate
from tests.helpers import SAFE, scan_of


class TestContracts(unittest.TestCase):
    def test_schemas_are_valid(self):
        for path in SCHEMAS.values():
            schema = json.loads(path.read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)

    def test_quality_result(self):
        result = QualityAgent().analyze(scan_of(SAFE))
        validate("quality", result)
        for change in ({"defect_probability": None}, {"status": "ok"}):
            with self.assertRaises(ValidationError):
                validate("quality", {**result, **change})

    def test_renamed_key_is_detected(self):
        result = QualityAgent().analyze(scan_of(SAFE))
        result["probability"] = result.pop("defect_probability")
        with self.assertRaises(ValidationError):
            validate("quality", result)

    def test_not_ready_decision(self):
        validate("decision", DecisionAgent().analyze(None, None))


if __name__ == "__main__":
    unittest.main()

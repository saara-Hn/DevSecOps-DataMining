import joblib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_ROOT / "models" / "decision_tree.joblib"


class DecisionAgent:

    def __init__(self, model_path=MODEL_PATH):

        if hasattr(model_path, "predict"):
            self.model = model_path

        else:
            model_path = Path(model_path)

            if not model_path.exists():
                raise FileNotFoundError(
                    f"Decision Tree model not found: {model_path}"
                )

            self.model = joblib.load(model_path)

    def _not_ready(self, reason):
        return {
            "agent": "decision",
            "status": "not_ready",
            "decision": "NOT_READY",
            "reason": reason
        }

    def analyze(self, quality_result, security_result):

        # Check input types
        if not isinstance(quality_result, dict):
            return self._not_ready("Invalid or missing quality result")

        if not isinstance(security_result, dict):
            return self._not_ready("Invalid or missing security result")

        # Check analysis status
        if quality_result.get("status") != "completed":
            return self._not_ready("Quality analysis did not complete")

        if security_result.get("status") != "completed":
            return self._not_ready("Security analysis did not complete")

        # Read probabilities
        try:
            defect_probability = float(
                quality_result["defect_probability"]
            )

            vulnerability_probability = float(
                security_result["vulnerability_probability"]
            )

        except (KeyError, TypeError, ValueError):
            return self._not_ready("Missing or invalid probability")

        # Validate probability ranges
        if not (
            0 <= defect_probability <= 1
            and 0 <= vulnerability_probability <= 1
        ):
            return self._not_ready("Probability must be between 0 and 1")

        # Predict decision
        features = [[
            defect_probability,
            vulnerability_probability
        ]]

        prediction = str(self.model.predict(features)[0])

        if prediction == "ALLOW":
            decision = "PASS"
        elif prediction == "BLOCK":
            decision = "BLOCK"
        else:
            return self._not_ready(
                f"Unexpected model prediction: {prediction}"
            )

        return {
            "agent": "decision",
            "status": "completed",
            "decision": decision,
            "reason": "Decision predicted by Decision Tree",
            "defect_probability": defect_probability,
            "vulnerability_probability": vulnerability_probability
        }




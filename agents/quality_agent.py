
from pathlib import Path

import joblib
import pandas as pd


# Chemin vers le modèle entraîné
MODEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "models"
    / "quality_random_forest.joblib"
)


class QualityAgent:
    """Agent de prédiction des défauts logiciels."""

    def __init__(self, model_path=MODEL_PATH):
        if not Path(model_path).exists():
            raise FileNotFoundError(
                f"Modèle introuvable : {model_path}. "
                "Exécute d'abord train_model.py."
            )

        saved = joblib.load(model_path)

        self.model = saved["model"]
        self.features = saved["features"]
        self.target = saved["target"]

    def analyze(self, code_metrics):
        """
        code_metrics : dictionnaire contenant les 21 métriques
        numériques attendues par le modèle.
        """
        missing = [
            feature
            for feature in self.features
            if feature not in code_metrics
        ]

        if missing:
            raise ValueError(
                f"Métriques manquantes : {missing}"
            )

        # Respecter exactement l'ordre des caractéristiques
        X = pd.DataFrame(
            [[code_metrics[name] for name in self.features]],
            columns=self.features,
        )

        prediction = bool(self.model.predict(X)[0])

        probabilities = self.model.predict_proba(X)[0]
        classes = list(self.model.classes_)

        defect_probability = float(
            probabilities[classes.index(True)]
        )

        return {
            "agent": "quality",
            "prediction": prediction,
            "label": (
                "defect_prone"
                if prediction
                else "not_defect_prone"
            ),
            "defect_probability": round(
                defect_probability, 4
            ),
            "model": "RandomForest",
        }
/*مهم: هذا الـ Agent يستقبل مقاييس برمجية جاهزة في شكل قاموس Python. هو لا يستخرج المقاييس مباشرة من ملفات الكود المصدر؛ هذه خطوة إضافية يجب الاتفاق عليها مع الفريق قبل الادعاء أن النظام يحلل أي مستودع تلقائيًا.
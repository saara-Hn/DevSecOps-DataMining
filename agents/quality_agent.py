
import json
from pathlib import Path

import joblib
import pandas as pd

from repository_analyzer import (
    analyze_repository as analyze_lizard_repository
)

# Chemin du projet
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Chemin vers le modele KC1
MODEL_PATH = (
    PROJECT_ROOT
    / "models"
    / "quality_random_forest.joblib"
)

# Chemin du resultat partage avec Agent 3
QUALITY_RESULT_PATH = (
    PROJECT_ROOT
    / "reports"
    / "quality_result.json"
)


class QualityAgent:
    """Agent d'analyse de la qualite logicielle."""

    def __init__(self, model_path=MODEL_PATH):
        self.model = None
        self.features = None
        self.target = None

        # Le modele KC1 est facultatif pour l'analyse Lizard.
        if Path(model_path).exists():
            saved = joblib.load(model_path)

            self.model = saved["model"]
            self.features = saved["features"]
            self.target = saved["target"]

    def analyze(self, code_metrics):
        """
        Prediction KC1 uniquement.
        code_metrics doit contenir les 21 features attendues.
        """

        if self.model is None:
            raise FileNotFoundError(
                "Modele KC1 introuvable. "
                "Execute d'abord train_model.py."
            )

        missing = [
            feature
            for feature in self.features
            if feature not in code_metrics
        ]

        if missing:
            raise ValueError(
                f"Metriques KC1 manquantes : {missing}"
            )

        X = pd.DataFrame(
            [[code_metrics[name] for name in self.features]],
            columns=self.features
        )

        prediction = bool(self.model.predict(X)[0])

        probabilities = self.model.predict_proba(X)[0]
        classes = list(self.model.classes_)

        defect_probability = float(
            probabilities[classes.index(True)]
        )

        return {
            "agent": "quality",
            "analysis_tool": "RandomForest_KC1",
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
            "kc1_model_used": True
        }

    def analyze_repository(self, repository_path):
        """
        Analyse un repository avec Lizard.
        Sauvegarde un resultat JSON compatible avec le contrat
        partage avec Agent 3.
        Le modele Random Forest KC1 n'est pas utilise ici.
        """

        root = Path(repository_path).resolve()

        if not root.exists() or not root.is_dir():
            raise ValueError(
                f"Repository introuvable : {root}"
            )

        report = analyze_lizard_repository(root)
        summary = report["summary"]

        # Determiner le statut de l'analyse
        if summary["files_analyzed"] == 0:
            status = "failed"
        elif summary["files_with_errors"] > 0:
            status = "partial"
        else:
            status = "completed"

        # Format commun convenu pour Agent 3
        quality_result = {
            "agent": "quality",
            "status": status,
            "analysis_tool": "Lizard",
            "repository": report["repository"],
            "quality_metrics": {
                "files_analyzed": summary["files_analyzed"],
                "files_with_errors": summary["files_with_errors"],
                "total_nloc": summary["total_nloc"],
                "total_functions": summary["total_functions"],
                "average_cyclomatic_complexity":
                    summary["average_cyclomatic_complexity"]
            },
            "high_complexity_functions":
                summary["high_complexity_functions"],
            "kc1_model_used": False
        }

        # Creer le dossier reports s'il n'existe pas
        QUALITY_RESULT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        # Sauvegarder le resultat partage
        QUALITY_RESULT_PATH.write_text(
            json.dumps(
                quality_result,
                indent=2,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        # Retourner aussi les anciennes informations
        # pour conserver la compatibilite avec les tests existants.
        return {
            **quality_result,
            "summary": summary,
            "files": report["files"],
            "kc1_model": {
                "used": False,
                "reason": (
                    "Lizard metrics are not compatible "
                    "with the 21 KC1 features."
                )
            },
            "note": report["note"],
            "result_file": str(QUALITY_RESULT_PATH)
        }

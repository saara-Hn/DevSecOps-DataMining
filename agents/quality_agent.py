"""Agent 1 : prédiction des défauts logiciels (Random Forest, NASA/KC1)."""

import joblib
import pandas as pd

from analysis.kc1_metrics import FEATURES
from config import DEFECT_THRESHOLD, QUALITY_MODEL


class QualityAgent:
    """Calcule une probabilité de défaut par fonction à partir des métriques KC1."""

    name = "quality"

    def __init__(self, model_path=QUALITY_MODEL):
        if not model_path.exists():
            raise FileNotFoundError(
                f"Modèle introuvable : {model_path}. "
                "Exécutez : python -m training.train_quality_model"
            )
        saved = joblib.load(model_path)
        self.model = saved["model"]
        self.features = saved["features"]

        if self.features != FEATURES:
            raise ValueError("Les features du modèle ne correspondent pas à KC1.")
        # Un seul processus suffit pour la prédiction et évite un surcoût.
        self.model.n_jobs = 1

    def predict(self, metrics_list):
        """Retourne la probabilité de défaut de chaque dictionnaire de métriques."""
        if not metrics_list:
            return []

        for metrics in metrics_list:
            missing = [f for f in self.features if f not in metrics]
            if missing:
                raise ValueError(f"Métriques KC1 manquantes : {missing}")

        frame = pd.DataFrame(metrics_list)[self.features].astype(float)
        if frame.isna().any().any():
            raise ValueError("Les métriques KC1 contiennent des valeurs manquantes.")

        column = list(self.model.classes_).index(True)
        return self.model.predict_proba(frame)[:, column].tolist()

    def analyze(self, scan):
        """Analyse un RepositoryScan et retourne un résultat conforme au contrat."""
        functions = scan.functions
        probabilities = self.predict([f.kc1_metrics for f in functions])

        if not functions:
            status = "failed"
        elif scan.errors:
            status = "partial"
        else:
            status = "completed"

        complexities = [f.cyclomatic_complexity for f in functions]
        rows = [
            {
                "file": f.file,
                "function": f.name,
                "start_line": f.start_line,
                "end_line": f.end_line,
                "defect_probability": round(p, 4),
                "defect_prone": p >= DEFECT_THRESHOLD,
                "cyclomatic_complexity": f.cyclomatic_complexity,
                "metrics": {k: round(v, 4) for k, v in f.kc1_metrics.items()},
            }
            for f, p in zip(functions, probabilities)
        ]

        return {
            "agent": self.name,
            "status": status,
            "repository": scan.repository,
            "model": "RandomForest (NASA KC1)",
            # Probabilité de la fonction la plus risquée du dépôt.
            "defect_probability": (
                round(max(probabilities), 4) if probabilities else None
            ),
            "metrics": {
                "files_found": scan.files_found,
                "files_analyzed": scan.files_analyzed,
                "files_with_errors": len(scan.errors),
                "functions_analyzed": len(functions),
                "defect_prone_functions": sum(r["defect_prone"] for r in rows),
                "total_nloc": scan.total_nloc,
                "average_cyclomatic_complexity": (
                    round(sum(complexities) / len(complexities), 2)
                    if complexities else 0
                ),
            },
            "functions": rows,
            "errors": scan.errors,
        }

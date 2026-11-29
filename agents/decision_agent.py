"""Agent 3 : verdict de mise en production (arbre de décision).

L'arbre reçoit, pour chaque fonction, la probabilité de défaut (Agent 1) et la
probabilité de vulnérabilité (Agent 2), et estime le risque de la fonction. Le
verdict du dépôt est celui de sa fonction la plus risquée :

    PASS   : risque faible            REVIEW    : incertain, revue humaine
    BLOCK  : risque élevé             NOT_READY : analyse incomplète (jamais PASS)

Deux garde-fous fixes complètent l'arbre. Ils ne peuvent que durcir le verdict :
un appel dangereux connu le durcit d'un cran, du code hors périmètre interdit PASS.
"""

import math

import joblib
import numpy as np

from config import DECISION_MODEL

FEATURES = ["defect_probability", "vulnerability_probability"]

SEVERITY = ["PASS", "REVIEW", "BLOCK"]
ESCALATION = {"PASS": "REVIEW", "REVIEW": "BLOCK", "BLOCK": "BLOCK"}


def check_probability(value):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not 0 <= value <= 1
    ):
        raise ValueError(f"probabilité absente ou hors de [0, 1] : {value!r}")
    return float(value)


class DecisionAgent:
    name = "decision"

    def __init__(self, model_path=DECISION_MODEL):
        if not model_path.exists():
            raise FileNotFoundError(
                f"Modèle introuvable : {model_path}. "
                "Exécutez : python -m training.train_decision_model"
            )
        saved = joblib.load(model_path)
        if not isinstance(saved, dict) or saved.get("features") != FEATURES:
            raise ValueError(
                "Arbre de décision incompatible avec cette version du projet. "
                "Exécutez : python -m training.train_decision_model"
            )
        self.model = saved["model"]
        self.pass_below = saved["pass_below"]
        self.block_from = saved["block_from"]

    def _result(self, repository, decision, reason, **extra):
        return {
            "agent": self.name,
            "status": "not_ready" if decision == "NOT_READY" else "completed",
            "repository": repository,
            "model": "DecisionTree",
            "decision": decision,
            "reason": reason,
            "risk_probability": None,
            "deciding_function": None,
            "rules": [],
            "functions": [],
            "warnings": [],
            **extra,
        }

    def _tree_verdict(self, risk):
        if risk >= self.block_from:
            return "BLOCK"
        return "PASS" if risk < self.pass_below else "REVIEW"

    def _path(self, row):
        """Conditions de l'arbre qui ont mené au risque de cette fonction."""
        tree = self.model.tree_
        rules, node = [], 0
        while tree.children_left[node] != tree.children_right[node]:
            index = tree.feature[node]
            # float32 : même représentation que celle utilisée par scikit-learn.
            value, threshold = np.float32(row[index]), tree.threshold[node]
            goes_left = value <= threshold
            rules.append(
                f"{FEATURES[index]} = {value:.3f} "
                f"{'<=' if goes_left else '>'} {threshold:.3f}"
            )
            node = tree.children_left[node] if goes_left else tree.children_right[node]
        return rules

    def analyze(self, quality_result, security_result):
        inputs = (("qualité", quality_result), ("sécurité", security_result))
        for label, result in inputs:
            if not isinstance(result, dict):
                return self._result("", "NOT_READY", f"Résultat {label} absent.")

        repository = quality_result.get("repository", "")
        for label, result in inputs:
            if result.get("status") != "completed":
                return self._result(
                    repository, "NOT_READY",
                    f"Analyse {label} non terminée (statut : {result.get('status')}).",
                )

        try:
            def key(row):
                return row["file"], row["start_line"], row["end_line"]

            units = {key(r): r for r in quality_result["functions"]}
            security = {key(r): r for r in security_result["functions"]}
            if not units or units.keys() != security.keys():
                raise ValueError("les agents n'ont pas noté les mêmes fonctions")
            rows = [
                [
                    check_probability(unit["defect_probability"]),
                    check_probability(security[k]["vulnerability_probability"]),
                ]
                for k, unit in units.items()
            ]
            calls = [security[k]["dangerous_calls"] for k in units]
        except (KeyError, TypeError, ValueError) as error:
            return self._result(repository, "NOT_READY", f"Données invalides : {error}")

        column = list(self.model.classes_).index(1)
        risks = self.model.predict_proba(rows)[:, column].tolist()
        functions = [
            {
                "file": unit["file"],
                "function": unit.get("function", ""),
                "start_line": unit["start_line"],
                "end_line": unit["end_line"],
                "risk_probability": round(risk, 4),
                "tree_decision": self._tree_verdict(risk),
                "decision": (
                    ESCALATION[self._tree_verdict(risk)]
                    if dangerous else self._tree_verdict(risk)
                ),
            }
            for unit, risk, dangerous in zip(units.values(), risks, calls)
        ]

        # Fonction au verdict le plus sévère, puis la plus risquée.
        worst = max(
            range(len(rows)),
            key=lambda i: (
                SEVERITY.index(functions[i]["decision"]), risks[i], rows[i][1]
            ),
        )
        decision = functions[worst]["decision"]
        blocked = sum(f["decision"] == "BLOCK" for f in functions)
        reason = {
            "PASS": "Risque faible : déploiement autorisé.",
            "REVIEW": "Revue humaine requise avant déploiement.",
            "BLOCK": f"Déploiement bloqué : {blocked} fonction(s) à risque élevé.",
        }[decision]

        warnings = []
        for unit, dangerous in zip(units.values(), calls):
            if dangerous:
                warnings.append(
                    f"{unit['file']}:{unit['start_line']} appelle "
                    f"{', '.join(dangerous)} (dangereux) : verdict durci."
                )
        unsupported = security_result.get("unsupported_files") or []
        if unsupported:
            warnings.append(
                f"{len(unsupported)} fichier(s) hors périmètre C/C++ non analysé(s)."
            )
            if decision == "PASS":
                decision = "REVIEW"
                reason = (
                    "Risque faible sur le C/C++, mais une partie du code "
                    "n'a pas pu être analysée : revue humaine requise."
                )

        return self._result(
            repository, decision, reason,
            risk_probability=functions[worst]["risk_probability"],
            deciding_function=functions[worst],
            rules=self._path(rows[worst]),
            functions=functions,
            warnings=warnings,
        )

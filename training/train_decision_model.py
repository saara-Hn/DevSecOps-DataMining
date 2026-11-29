"""Entraîne l'arbre de décision d'Agent 3.

Chaque exemple est une fonction réelle de DiverseVul, décrite par la sortie
d'Agent 1 et celle d'Agent 2, avec son étiquette réelle (vulnérable ou non).
Aucune règle n'est écrite à la main.

Les seuils PASS et BLOCK sont choisis par validation croisée (par projet) selon
deux erreurs tolérées ; le test utilise des projets jamais vus.

Prérequis : python -m training.build_decision_dataset
Usage     : python -m training.train_decision_model
"""

import json

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, cross_val_predict
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree

from agents.decision_agent import FEATURES
from config import DECISION_MODEL, EVALUATION_DIR
from training.build_decision_dataset import CACHE

SEED = 42
PARAMETERS = {"max_depth": 3, "min_samples_leaf": 20, "random_state": SEED}

# Erreurs tolérées, par fonction.
MAX_MISSED = 0.10         # fonctions vulnérables classées PASS
MAX_FALSE_BLOCK = 0.15    # fonctions saines classées BLOCK


def load():
    frame = pd.read_csv(CACHE)
    frame["project"] = frame.project.fillna("inconnu")
    return frame.rename(columns={"defect": FEATURES[0], "max": FEATURES[1]})


def choose_thresholds(risk, labels):
    """Plus larges zones PASS et BLOCK respectant les erreurs tolérées."""
    grid = np.arange(0.05, 0.96, 0.01)
    pass_below = max(
        [t for t in grid if np.mean(risk[labels == 1] < t) <= MAX_MISSED], default=0.0
    )
    block_from = min(
        [t for t in grid if np.mean(risk[labels == 0] >= t) <= MAX_FALSE_BLOCK],
        default=1.01,
    )
    return round(float(pass_below), 2), round(float(max(block_from, pass_below)), 2)


def repository_rates(risk, labels, pass_below, block_from):
    """Verdicts de dépôts simulés (verdict de la fonction la plus risquée)."""
    rng = np.random.default_rng(SEED)
    safe, vulnerable = risk[labels == 0], risk[labels == 1]
    table = {}
    for size in (1, 3, 5, 10, 20):
        clean = rng.choice(safe, (5000, size)).max(axis=1)
        infected = np.maximum(
            rng.choice(safe, (5000, size - 1)).max(axis=1, initial=0),
            rng.choice(vulnerable, 5000),
        )
        table[f"{size}_fonctions"] = {
            name: {
                "PASS": round(float(np.mean(worst < pass_below)), 3),
                "REVIEW": round(float(np.mean(
                    (worst >= pass_below) & (worst < block_from))), 3),
                "BLOCK": round(float(np.mean(worst >= block_from)), 3),
            }
            for name, worst in (
                ("depot_sain", clean), ("depot_avec_une_faille", infected)
            )
        }
    return table


def main():
    frame = load()
    dev_index, test_index = next(
        GroupShuffleSplit(1, test_size=0.30, random_state=SEED)
        .split(frame, groups=frame.project)
    )
    dev, test = frame.iloc[dev_index], frame.iloc[test_index]

    out_of_fold = cross_val_predict(
        DecisionTreeClassifier(**PARAMETERS),
        dev[FEATURES].to_numpy(), dev.label, groups=dev.project,
        cv=GroupKFold(5), method="predict_proba",
    )[:, 1]
    pass_below, block_from = choose_thresholds(out_of_fold, dev.label.to_numpy())

    model = DecisionTreeClassifier(**PARAMETERS).fit(dev[FEATURES].to_numpy(), dev.label)
    risk = model.predict_proba(test[FEATURES].to_numpy())[:, 1]
    labels = test.label.to_numpy()
    verdict = np.where(
        risk >= block_from, "BLOCK", np.where(risk < pass_below, "PASS", "REVIEW")
    )

    calls = test.dangerous.to_numpy()
    hardened = np.where(
        calls & (verdict == "PASS"), "REVIEW",
        np.where(calls & (verdict == "REVIEW"), "BLOCK", verdict),
    )

    def counts(decisions):
        return {
            name: {v: int(np.sum((labels == k) & (decisions == v)))
                   for v in ("PASS", "REVIEW", "BLOCK")}
            for name, k in (("saines", 0), ("vulnerables", 1))
        }

    all_risk = model.predict_proba(frame[FEATURES].to_numpy())[:, 1]
    review_calls = frame[
        frame.dangerous & (all_risk >= pass_below) & (all_risk < block_from)
    ]

    def auc(part, column):
        return round(float(roc_auc_score(part.label, part[column])), 4)

    evaluation = {
        "agent": "decision",
        "model": "DecisionTree",
        "features": FEATURES,
        "parameters": PARAMETERS,
        "tolerated_errors": {
            "vulnerable_functions_passed": MAX_MISSED,
            "safe_functions_blocked": MAX_FALSE_BLOCK,
        },
        "thresholds": {"pass_below": pass_below, "block_from": block_from},
        "cross_validation_roc_auc": round(
            float(roc_auc_score(dev.label, out_of_fold)), 4),
        "test": {
            "functions": len(test),
            "projects": int(test.project.nunique()),
            "roc_auc": round(float(roc_auc_score(labels, risk)), 4),
            "quality_agent_auc": auc(test, FEATURES[0]),
            "security_agent_auc": auc(test, FEATURES[1]),
            "tree_verdicts": counts(verdict),
            "final_verdicts_with_guard": counts(hardened),
        },
        "guard_evidence": {
            "review_functions_with_dangerous_call": len(review_calls),
            "of_which_vulnerable": int(review_calls.label.sum()),
        },
        "simulated_repositories": repository_rates(risk, labels, pass_below, block_from),
        "agents_on_unseen_functions": {
            "functions": len(frame),
            "quality_auc_vs_vulnerability": auc(frame, FEATURES[0]),
            "security_auc": auc(frame, FEATURES[1]),
            "security_auc_first_window_only": auc(frame, "first"),
            "security_recall": round(
                float((frame[frame.label == 1][FEATURES[1]] >= .5).mean()), 4),
            "security_false_alarm_rate": round(
                float((frame[frame.label == 0][FEATURES[1]] >= .5).mean()), 4),
            "code_length_auc": auc(frame, "chars"),
        },
        "note": (
            "Fonctions équilibrées 50/50 ; DiverseVul en contient environ 5,7 % de "
            "vulnérables. Ces taux ne sont pas des fréquences de production."
        ),
    }

    joblib.dump(
        {"model": model, "features": FEATURES,
         "pass_below": pass_below, "block_from": block_from},
        DECISION_MODEL,
    )
    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    (EVALUATION_DIR / "decision_evaluation.json").write_text(
        json.dumps(evaluation, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    rules = export_text(model, feature_names=FEATURES, show_weights=True, decimals=3)
    (EVALUATION_DIR / "decision_tree_rules.txt").write_text(rules, encoding="utf-8")

    plt.figure(figsize=(22, 9))
    plot_tree(model, feature_names=FEATURES, class_names=["sain", "vulnérable"],
              filled=True, rounded=True, proportion=True, fontsize=9)
    plt.tight_layout()
    plt.savefig(EVALUATION_DIR / "decision_tree.png", dpi=110)

    print(json.dumps(evaluation, indent=2, ensure_ascii=False))
    print(rules)


if __name__ == "__main__":
    main()

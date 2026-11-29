"""Entraîne et évalue le Random Forest d'Agent 1 sur NASA/KC1.

Usage : python -m training.train_quality_model [--save-model]

Sans --save-model, seule l'évaluation est recalculée : le modèle versionné
n'est pas remplacé.
"""

import argparse
import json

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

from config import EVALUATION_DIR, KC1_DATASET, QUALITY_MODEL

TARGET = "defects"


def train_and_evaluate(frame):
    X = frame.drop(columns=[TARGET]).select_dtypes(include="number")
    y = frame[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    model = RandomForestClassifier(
        n_estimators=300, random_state=42, class_weight="balanced", n_jobs=-1
    ).fit(X_train, y_train)

    predicted = model.predict(X_test)
    probabilities = model.predict_proba(X_test)[:, list(model.classes_).index(True)]
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, predicted, average="binary", pos_label=True, zero_division=0
    )
    return model, X.columns.tolist(), {
        "samples": int(len(frame)),
        "training_samples": int(len(X_train)),
        "testing_samples": int(len(X_test)),
        "accuracy": round(float(accuracy_score(y_test, predicted)), 4),
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1_score": round(float(f1), 4),
        "roc_auc": round(float(roc_auc_score(y_test, probabilities)), 4),
        "confusion_matrix": confusion_matrix(
            y_test, predicted, labels=[False, True]
        ).tolist(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save-model", action="store_true")
    args = parser.parse_args()

    frame = pd.read_csv(KC1_DATASET)
    if TARGET not in frame.columns:
        raise ValueError(f"Colonne cible introuvable : {TARGET}")

    model, features, raw = train_and_evaluate(frame)
    # Les doublons se retrouvent dans l'entraînement ET le test : les retirer
    # donne une estimation plus honnête de la généralisation.
    _, _, deduplicated = train_and_evaluate(frame.drop_duplicates())

    evaluation = {
        "agent": "quality",
        "model": "RandomForest",
        "dataset": KC1_DATASET.name,
        "number_of_features": len(features),
        "confusion_matrix_class_order": ["Sans défaut", "Avec défaut"],
        "duplicate_rows": int(frame.duplicated().sum()),
        "evaluation_all_rows": raw,
        "evaluation_without_duplicates": deduplicated,
        "note": (
            "evaluation_all_rows correspond au modèle livré. Elle est optimiste : "
            "des lignes identiques figurent dans l'entraînement et dans le test."
        ),
    }

    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    (EVALUATION_DIR / "quality_evaluation.json").write_text(
        json.dumps(evaluation, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    pd.Series(
        model.feature_importances_, index=features, name="importance"
    ).sort_values(ascending=False).to_csv(
        EVALUATION_DIR / "quality_feature_importance.csv"
    )
    ConfusionMatrixDisplay(
        pd.DataFrame(raw["confusion_matrix"]).to_numpy(),
        display_labels=["Sans défaut", "Avec défaut"],
    ).plot(cmap="Blues", colorbar=False)
    plt.title("Agent 1 - Random Forest (KC1)")
    plt.tight_layout()
    plt.savefig(EVALUATION_DIR / "quality_confusion_matrix.png", dpi=150)

    print(json.dumps(evaluation, indent=2, ensure_ascii=False))

    if args.save_model:
        joblib.dump(
            {
                "model": model,
                "features": features,
                "target": TARGET,
                "dataset": KC1_DATASET.name,
                "number_of_features": len(features),
            },
            QUALITY_MODEL,
        )
        print("Modèle enregistré :", QUALITY_MODEL)


if __name__ == "__main__":
    main()

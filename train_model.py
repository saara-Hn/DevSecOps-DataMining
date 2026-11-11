
from pathlib import Path
import json

import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    roc_auc_score,
)

# 1. Chemins
DATA_PATH = Path("data/kc1.csv")
MODEL_PATH = Path("models/quality_random_forest.joblib")
REPORT_PATH = Path("reports/quality_evaluation.json")
IMPORTANCE_PATH = Path("models/feature_importance.csv")

# 2. Charger le dataset
df = pd.read_csv(DATA_PATH)

TARGET = "defects"

if TARGET not in df.columns:
    raise ValueError(f"Colonne cible introuvable : {TARGET}")

X = df.drop(columns=[TARGET])
y = df[TARGET]

X = X.select_dtypes(include="number")

if X.shape[1] == 0:
    raise ValueError("Aucune caractéristique numérique trouvée.")

if y.nunique() != 2:
    raise ValueError("La cible doit contenir exactement deux classes.")

print("Dimensions du dataset :", df.shape)
print("Nombre de caractéristiques :", X.shape[1])
print("\nRépartition de la cible :")
print(y.value_counts())

# 3. Séparation Training / Testing
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y,
)

# 4. Création et entraînement du modèle
model = RandomForestClassifier(
    n_estimators=300,
    random_state=42,
    class_weight="balanced",
    n_jobs=-1,
)

model.fit(X_train, y_train)

# 5. Prédictions
y_pred = model.predict(X_test)

# 6. Évaluation
accuracy = accuracy_score(y_test, y_pred)

report = classification_report(
    y_test,
    y_pred,
    labels=[False, True],
    target_names=["Sans défaut", "Avec défaut"],
    zero_division=0,
    output_dict=True,
)

matrix = confusion_matrix(
    y_test,
    y_pred,
    labels=[False, True],
)

probabilities = model.predict_proba(X_test)[
    :, list(model.classes_).index(True)
]

roc_auc = roc_auc_score(y_test, probabilities)

print("\n--- Accuracy ---")
print(f"{accuracy:.4f}")

print("\n--- Rapport de classification ---")
print(classification_report(
    y_test,
    y_pred,
    labels=[False, True],
    target_names=["Sans défaut", "Avec défaut"],
    zero_division=0,
))

print("\n--- Matrice de confusion ---")
print(matrix)

print("\n--- ROC-AUC ---")
print(f"{roc_auc:.4f}")

# 7. Importance des caractéristiques
importance = pd.Series(
    model.feature_importances_,
    index=X.columns,
).sort_values(ascending=False)

print("\n--- Top 10 des caractéristiques ---")
print(importance.head(10))

# 8. Sauvegarder les résultats d'évaluation
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

evaluation = {
    "agent": "quality",
    "model": "RandomForest",
    "dataset": DATA_PATH.name,
    "dataset_shape": list(df.shape),
    "number_of_features": int(X.shape[1]),
    "training_samples": int(len(X_train)),
    "testing_samples": int(len(X_test)),
    "accuracy": float(accuracy),
    "roc_auc": float(roc_auc),
    "classification_report": report,
    "confusion_matrix": matrix.tolist(),
    "confusion_matrix_class_order": [
        "Sans défaut",
        "Avec défaut",
    ],
}

with open(REPORT_PATH, "w", encoding="utf-8") as file:
    json.dump(evaluation, file, indent=4, ensure_ascii=False)

# 9. Sauvegarder l'importance des caractéristiques
IMPORTANCE_PATH.parent.mkdir(parents=True, exist_ok=True)

importance.rename("importance").to_csv(
    IMPORTANCE_PATH,
    encoding="utf-8",
)

# 10. Sauvegarder le modèle
MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

joblib.dump(
    {
        "model": model,
        "features": X.columns.tolist(),
        "target": TARGET,
        "dataset": DATA_PATH.name,
        "number_of_features": int(X.shape[1]),
    },
    MODEL_PATH,
)

print("\n--- Sauvegardes terminées ---")
print("Modèle :", MODEL_PATH)
print("Évaluation :", REPORT_PATH)
print("Importance :", IMPORTANCE_PATH)

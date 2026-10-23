
from pathlib import Path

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

# 1. Charger le dataset
DATA_PATH = Path("data/kc1.csv")
MODEL_PATH = Path("models/quality_random_forest.joblib")

df = pd.read_csv(DATA_PATH)

# 2. Définir la cible et les caractéristiques
TARGET = "defects"

X = df.drop(columns=[TARGET])
y = df[TARGET]

# Vérifier que toutes les caractéristiques sont numériques
X = X.select_dtypes(include="number")

if X.shape[1] == 0:
    raise ValueError("Aucune caractéristique numérique trouvée.")

if y.nunique() != 2:
    raise ValueError("La cible doit contenir exactement deux classes.")

print("Dimensions du dataset :", df.shape)
print("Nombre de caractéristiques :", X.shape[1])
print("\nRépartition de la cible :")
print(y.value_counts())

# 3. Séparer les données en entraînement et test
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y,
)

# 4. Créer et entraîner Random Forest
model = RandomForestClassifier(
    n_estimators=300,
    random_state=42,
    class_weight="balanced",
    n_jobs=-1,
)

model.fit(X_train, y_train)

# 5. Prédire sur les données de test
y_pred = model.predict(X_test)

# 6. Évaluer le modèle
print("\n--- Accuracy ---")
print(f"{accuracy_score(y_test, y_pred):.4f}")

print("\n--- Rapport de classification ---")
print(
    classification_report(
        y_test,
        y_pred,
        labels=[False, True],
        target_names=["Sans défaut", "Avec défaut"],
        zero_division=0,
    )
)

print("\n--- Matrice de confusion ---")
print("Ordre des classes : False, True")
print(confusion_matrix(y_test, y_pred, labels=[False, True]))

if hasattr(model, "predict_proba"):
    probabilities = model.predict_proba(X_test)[:, list(model.classes_).index(True)]
    print("\n--- ROC-AUC ---")
    print(f"{roc_auc_score(y_test, probabilities):.4f}")

# 7. Afficher les caractéristiques les plus importantes
importance = pd.Series(
    model.feature_importances_,
    index=X.columns,
).sort_values(ascending=False)

print("\n--- Top 10 des caractéristiques importantes ---")
print(importance.head(10))

# 8. Sauvegarder le modèle et ses informations
MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

joblib.dump(
    {
        "model": model,
        "features": X.columns.tolist(),
        "target": TARGET,
        "dataset": DATA_PATH.name,
    },
    MODEL_PATH,
)

print(f"\nModèle sauvegardé dans : {MODEL_PATH}")

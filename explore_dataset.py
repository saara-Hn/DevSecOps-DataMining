
from pathlib import Path
import pandas as pd

data_folder = Path("data")
dataset_path = data_folder / "KC1.csv"

if not dataset_path.exists():
    print("Erreur : le fichier data/KC1.csv est introuvable.")
    print("Vérifie le nom et l'emplacement du fichier CSV.")
else:
    df = pd.read_csv(dataset_path)

    print("\n--- Dimensions ---")
    print(df.shape)

    print("\n--- Premières lignes ---")
    print(df.head().to_string())

    print("\n--- Noms des colonnes ---")
    print(df.columns.tolist())

    print("\n--- Types des colonnes ---")
    print(df.dtypes)

    print("\n--- Valeurs manquantes ---")
    print(df.isnull().sum())

    print("\n--- Valeurs distinctes ---")
    print(df.nunique())

    print("\n--- Informations générales ---")
    df.info()

print("\n--- Analyse de la cible defects ---")
print(df["defects"].value_counts(dropna=False))

print("\n--- Pourcentages de la cible ---")
print(
    df["defects"]
    .value_counts(normalize=True, dropna=False)
    .mul(100)
    .round(2)
)

print("\n--- Valeurs manquantes ---")
print(df.isnull().sum())

print("\n--- Types des colonnes ---")
print(df.dtypes)

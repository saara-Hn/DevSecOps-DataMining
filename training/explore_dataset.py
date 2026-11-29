"""Exploration du dataset KC1.  Usage : python -m training.explore_dataset"""

import sys

import pandas as pd

from config import KC1_DATASET


def main():
    if not KC1_DATASET.exists():
        print(f"Erreur : {KC1_DATASET} est introuvable.")
        return 1

    df = pd.read_csv(KC1_DATASET)
    print("--- Dimensions ---\n", df.shape)
    print("\n--- Premières lignes ---\n", df.head().to_string())
    print("\n--- Types ---\n", df.dtypes)
    print("\n--- Valeurs manquantes ---\n", df.isnull().sum())
    print("\n--- Lignes dupliquées ---\n", df.duplicated().sum())
    print("\n--- Cible (effectifs) ---\n", df["defects"].value_counts())
    print(
        "\n--- Cible (%) ---\n",
        df["defects"].value_counts(normalize=True).mul(100).round(2),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

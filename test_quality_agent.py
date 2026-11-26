
import pandas as pd
import math
from agents.quality_agent import QualityAgent

DATA_PATH = "data/kc1.csv"
TARGET = "defects"


def check_result(result, index):
    """Vérifie la structure et la cohérence du résultat."""

    assert isinstance(result, dict), (
        f"Exemple {index}: le résultat doit être un dictionnaire."
    )

    required_keys = {
        "agent",
        "prediction",
        "label",
        "defect_probability",
        "model",
    }

    missing_keys = required_keys - result.keys()
    assert not missing_keys, (
        f"Exemple {index}: clés manquantes: {missing_keys}"
    )

    assert isinstance(result["prediction"], bool), (
        f"Exemple {index}: prediction doit être booléen."
    )

    probability = float(result["defect_probability"])

    assert math.isfinite(probability), (
        f"Exemple {index}: probabilité non finie."
    )

    assert 0.0 <= probability <= 1.0, (
        f"Exemple {index}: probabilité hors intervalle [0, 1]."
    )

    assert result["label"] in {
        "defect_prone",
        "not_defect_prone",
    }, f"Exemple {index}: label inattendu."

    expected_label = (
        "defect_prone"
        if result["prediction"]
        else "not_defect_prone"
    )

    assert result["label"] == expected_label, (
        f"Exemple {index}: prediction et label sont incohérents."
    )


def main():
    # 1. Charger le dataset
    df = pd.read_csv(DATA_PATH)

    features = [
        column for column in df.columns
        if column != TARGET
    ]

    # 2. Initialiser l'agent
    agent = QualityAgent()

    # 3. Sélectionner des exemples des deux classes
    indices = []

    for label in [False, True]:
        class_indices = df.index[df[TARGET] == label].tolist()
        indices.extend(class_indices[:3])

    indices = sorted(indices)

    print("=== Tests de Quality Agent ===")
    print(f"Nombre d'exemples à tester : {len(indices)}\n")

    # 4. Tester les prédictions
    for index in indices:
        sample = df.iloc[index][features].to_dict()

        result = agent.analyze(sample)
        check_result(result, index)

        actual = bool(df.iloc[index][TARGET])

        print(f"Exemple {index + 1}")
        print(f"  Défaut réel : {actual}")
        print(f"  Prédiction  : {result['prediction']}")
        print(f"  Label       : {result['label']}")
        print(
            "  Probabilité : "
            f"{float(result['defect_probability']):.4f}"
        )
        print("  Résultat    : OK\n")

    # 5. Tester une entrée incomplète
    print("=== Test d'une entrée incomplète ===")

    sample = df.iloc[0][features].to_dict()
    missing_feature = features[0]
    sample.pop(missing_feature)

    try:
        agent.analyze(sample)
    except (ValueError, KeyError) as error:
        print("OK : entrée incomplète détectée.")
        print(f"Message : {error}")
    else:
        raise AssertionError(
            "L'agent aurait dû refuser une entrée incomplète."
        )

    # 6. Tester une valeur non numérique
    print("\n=== Test d'une valeur invalide ===")

    sample = df.iloc[0][features].to_dict()
    sample[features[0]] = "valeur_invalide"

    try:
        agent.analyze(sample)
    except (ValueError, TypeError, KeyError) as error:
        print("OK : valeur invalide détectée.")
        print(f"Message : {error}")
    else:
        raise AssertionError(
            "L'agent aurait dû refuser une valeur non numérique."
        )

    print("\nTous les tests sont terminés avec succès.")


if __name__ == "__main__":
    main()

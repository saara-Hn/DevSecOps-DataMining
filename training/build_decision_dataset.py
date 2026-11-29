"""Construit les données d'Agent 3 : sorties réelles d'Agent 1 et d'Agent 2.

Les fonctions viennent de DiverseVul, avec leur étiquette réelle. Celles qui ont
servi à CodeBERT (entraînement, validation, test) sont exclues, afin que l'arbre
apprenne sur des prédictions honnêtes.

Usage : python -m training.build_decision_dataset
"""

import json

import pandas as pd

from agents.quality_agent import QualityAgent
from agents.security_agent import SecurityAgent
from analysis.kc1_metrics import compute_kc1_metrics
from analysis.repository_analyzer import find_dangerous_calls
from config import ROOT, find_diversevul

CACHE = ROOT / "training" / "cache" / "decision_functions.csv"

COLAB_ROWS = 33416      # enregistrements lus par le notebook d'entraînement
PER_CLASS = 800         # environ une heure de calcul sur CPU
MAX_CHARS = 12000       # fonctions géantes exclues (temps de calcul)


def load_held_out():
    path = find_diversevul()
    if path is None:
        raise FileNotFoundError("DiverseVul est absent du dossier data/.")

    rows = []
    with open(path, encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            item = json.loads(line)
            code = str(item["func"]).strip()
            if len(code) > 5:
                rows.append((code, int(item["target"]), item.get("project")))

    frame = pd.DataFrame(rows, columns=["code", "label", "project"])

    # Reproduit l'échantillon de train_security_model.py (graine 42).
    colab = frame.iloc[:COLAB_ROWS]
    used = pd.concat([
        colab[colab.label == label].sample(n=2500, random_state=42)
        for label in (0, 1)
    ])

    key = frame.code.str.replace(r"\s+", " ", regex=True)
    used_keys = set(key.loc[used.index])
    held = frame[~key.isin(used_keys) & ~key.duplicated()]
    held = held[held.code.str.len() <= MAX_CHARS]

    return pd.concat([
        held[held.label == label].sample(n=PER_CLASS, random_state=7)
        for label in (0, 1)
    ]).sample(frac=1, random_state=7).reset_index(drop=True)


def main():
    frame = load_held_out()
    print(f"{len(frame)} fonctions, {frame.project.nunique()} projets", flush=True)

    quality, security = QualityAgent(), SecurityAgent()
    frame["defect"] = quality.predict([compute_kc1_metrics(c) for c in frame.code])

    scores = []
    for start in range(0, len(frame), 100):
        scores += security.score_windows(frame.code[start:start + 100].tolist())
        print(f"{len(scores)}/{len(frame)}", flush=True)

    frame["first"] = [s[0] for s in scores]
    frame["max"] = [max(s) for s in scores]
    frame["mean"] = [sum(s) / len(s) for s in scores]
    frame["windows"] = [len(s) for s in scores]
    frame["chars"] = frame.code.str.len()
    frame["dangerous"] = [bool(find_dangerous_calls(c)) for c in frame.code]

    CACHE.parent.mkdir(parents=True, exist_ok=True)
    frame.drop(columns="code").to_csv(CACHE, index=False)
    print("Enregistré :", CACHE)


if __name__ == "__main__":
    main()

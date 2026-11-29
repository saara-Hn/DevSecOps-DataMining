"""Réentraîne CodeBERT (Agent 2) sur un échantillon aléatoire de DiverseVul.

Le modèle livré vient de notebooks/security_training_pipeline.ipynb. Ce script
en est la version corrigée : échantillon tiré dans TOUT le fichier (et non dans
ses premières lignes), découpage par projet et évaluation enregistrée à part.

Usage (GPU recommandé, par exemple Google Colab) :
    python -m training.train_security_model --per-class 2500 --epochs 2

Le résultat est écrit dans models/security_model_retrained/ : le modèle livré
n'est jamais écrasé automatiquement.
"""

import argparse
import json
import random

import numpy as np
import torch
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from config import (
    EVALUATION_DIR,
    MODELS_DIR,
    SECURITY_MAX_TOKENS,
    find_diversevul,
)

SEED = 42


class CodeDataset(Dataset):
    def __init__(self, records, tokenizer):
        self.labels = [r["label"] for r in records]
        self.encodings = tokenizer(
            [r["code"] for r in records],
            truncation=True, padding=True,
            max_length=SECURITY_MAX_TOKENS, return_tensors="pt",
        )

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, index):
        item = {k: v[index] for k, v in self.encodings.items()}
        item["labels"] = torch.tensor(self.labels[index])
        return item


def load_balanced_sample(per_class):
    """Échantillonnage par réservoir : un seul passage, mémoire bornée."""
    path = find_diversevul()
    if path is None:
        raise FileNotFoundError("DiverseVul est absent du dossier data/.")

    rng = random.Random(SEED)
    reservoirs, seen, invalid = {0: [], 1: []}, {0: 0, 1: 0}, 0

    with open(path, encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                code, label = str(item["func"]).strip(), int(item["target"])
            except (ValueError, KeyError, TypeError):
                invalid += 1
                continue
            if len(code) <= 5 or label not in reservoirs:
                continue

            seen[label] += 1
            record = {
                "code": code, "label": label,
                "project": item.get("project") or "inconnu",
            }
            bucket = reservoirs[label]
            if len(bucket) < per_class:
                bucket.append(record)
            else:
                position = rng.randrange(seen[label])
                if position < per_class:
                    bucket[position] = record

    print(f"Lus : {seen}, lignes invalides : {invalid}")
    if invalid:
        print("ATTENTION : fichier probablement incomplet (lignes invalides).")
    if min(seen.values()) == 0:
        raise ValueError("Les deux classes 0 et 1 sont nécessaires.")

    records = reservoirs[0] + reservoirs[1]
    rng.shuffle(records)
    return records, seen


def split_by_project(records, test_size):
    groups = [r["project"] for r in records]
    first, second = next(
        GroupShuffleSplit(1, test_size=test_size, random_state=SEED)
        .split(records, groups=groups)
    )
    return [records[i] for i in first], [records[i] for i in second]


def predict(model, dataset, device):
    model.eval()
    loss, probabilities = 0.0, []
    with torch.no_grad():
        for batch in DataLoader(dataset, batch_size=16):
            output = model(**{k: v.to(device) for k, v in batch.items()})
            loss += output.loss.item() * len(batch["labels"])
            probabilities += torch.softmax(output.logits, -1)[:, 1].tolist()
    return loss / len(dataset), np.array(probabilities)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-class", type=int, default=2500)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--base-model", default="microsoft/codebert-base")
    parser.add_argument("--output", default=str(MODELS_DIR / "security_model_retrained"))
    parser.add_argument(
        "--evaluation",
        default=str(EVALUATION_DIR / "security_evaluation_retrained.json"),
    )
    args = parser.parse_args()

    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("Appareil :", device)

    records, seen = load_balanced_sample(args.per_class)
    train, rest = split_by_project(records, 0.20)
    validation, test = split_by_project(rest, 0.50)
    print(f"train={len(train)} validation={len(validation)} test={len(test)}")

    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.base_model, num_labels=2
    ).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-5)
    loader = DataLoader(CodeDataset(train, tokenizer), batch_size=8, shuffle=True)
    validation_set = CodeDataset(validation, tokenizer)

    best = float("inf")
    for epoch in range(1, args.epochs + 1):
        model.train()
        for batch in loader:
            optimizer.zero_grad()
            model(**{k: v.to(device) for k, v in batch.items()}).loss.backward()
            optimizer.step()

        loss, _ = predict(model, validation_set, device)
        print(f"Époque {epoch} : perte de validation = {loss:.4f}")
        if loss < best:
            best = loss
            model.save_pretrained(args.output)
            tokenizer.save_pretrained(args.output)

    model = AutoModelForSequenceClassification.from_pretrained(args.output).to(device)
    _, probabilities = predict(model, CodeDataset(test, tokenizer), device)
    labels = np.array([r["label"] for r in test])
    predicted = (probabilities >= 0.5).astype(int)
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, predicted, average="binary", zero_division=0
    )

    evaluation = {
        "agent": "security",
        "model": "CodeBERT",
        "dataset": "DiverseVul",
        "records_read": seen,
        "split": "par projet (projets disjoints)",
        "training_samples": len(train),
        "testing_samples": len(test),
        "accuracy": round(float(accuracy_score(labels, predicted)), 4),
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1_score": round(float(f1), 4),
        "roc_auc": (
            round(float(roc_auc_score(labels, probabilities)), 4)
            if len(set(labels)) == 2 else None
        ),
        "confusion_matrix": confusion_matrix(labels, predicted, labels=[0, 1]).tolist(),
    }
    with open(args.evaluation, "w", encoding="utf-8") as file:
        json.dump(evaluation, file, indent=2, ensure_ascii=False)
    print(json.dumps(evaluation, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

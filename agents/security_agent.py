"""Agent 2 : détection de vulnérabilités C/C++ (CodeBERT affiné sur DiverseVul)."""

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from config import (
    SECURITY_BATCH_SIZE,
    SECURITY_MAX_TOKENS,
    SECURITY_MODEL,
    SECURITY_STRIDE,
    VULNERABLE_THRESHOLD,
)


def normalize_indentation(code):
    """Retire l'indentation : le score ne doit pas dépendre du style d'écriture.

    Sans cette étape, une même fonction change fortement de score selon qu'elle est
    indentée avec 4 espaces ou une tabulation (mesuré). Cause probable : le code sûr
    d'entraînement vient pour 45 % du noyau Linux, indenté par tabulations.
    """
    return "\n".join(line.strip() for line in code.strip().splitlines())


def risk_level(probability):
    if probability >= 0.8:
        return "CRITICAL"
    if probability >= 0.5:
        return "HIGH"
    if probability >= 0.2:
        return "MEDIUM"
    return "LOW"


class SecurityAgent:
    """Attribue une probabilité de vulnérabilité à chaque fonction.

    Le modèle a appris sur des fonctions C/C++ de 256 jetons au maximum. Une
    fonction plus longue est donc découpée en fenêtres qui se recouvrent, afin
    que son code soit lu en entier.
    """

    name = "security"

    def __init__(self, model_path=SECURITY_MODEL):
        weights = model_path / "model.safetensors"
        if not weights.exists():
            raise FileNotFoundError(
                f"Poids du modèle introuvables : {weights}. "
                "Le lien de téléchargement est dans README.md."
            )

        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        path = str(model_path)
        self.tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            path, local_files_only=True
        )
        if self.model.config.num_labels != 2:
            raise ValueError("Le modèle de sécurité doit avoir deux classes.")
        self.model.to(self.device).eval()

    def _windows(self, code):
        """Découpe une fonction en séquences de jetons de longueur bornée."""
        ids = self.tokenizer(code, add_special_tokens=False, verbose=False)["input_ids"]
        size = SECURITY_MAX_TOKENS - 2
        step = size - SECURITY_STRIDE

        windows = [ids[:size]]
        start = step
        while start + SECURITY_STRIDE < len(ids):
            windows.append(ids[start:start + size])
            start += step

        bos, eos = self.tokenizer.bos_token_id, self.tokenizer.eos_token_id
        return [[bos, *window, eos] for window in windows]

    def score_windows(self, codes):
        """Retourne, pour chaque code, la liste des probabilités de ses fenêtres."""
        flat, owners = [], []
        for index, code in enumerate(codes):
            for window in self._windows(normalize_indentation(code)):
                flat.append(window)
                owners.append(index)

        # Lots de longueurs proches : moins de remplissage, calcul plus rapide.
        order = sorted(range(len(flat)), key=lambda i: len(flat[i]))
        scores = [0.0] * len(flat)

        for start in range(0, len(order), SECURITY_BATCH_SIZE):
            batch = order[start:start + SECURITY_BATCH_SIZE]
            inputs = self.tokenizer.pad(
                {"input_ids": [flat[i] for i in batch]},
                return_tensors="pt",
            ).to(self.device)
            with torch.no_grad():
                logits = self.model(**inputs).logits
            for i, p in zip(batch, torch.softmax(logits, dim=-1)[:, 1].tolist()):
                scores[i] = p

        results = [[] for _ in codes]
        for owner, score in zip(owners, scores):
            results[owner].append(score)
        return results

    def analyze(self, scan):
        """Analyse un RepositoryScan et retourne un résultat conforme au contrat."""
        functions = scan.functions
        windows = self.score_windows([f.code for f in functions])
        probabilities = [max(w) for w in windows]

        if not functions:
            status = "failed"
        elif scan.errors:
            status = "partial"
        else:
            status = "completed"

        rows = [
            {
                "file": f.file,
                "function": f.name,
                "start_line": f.start_line,
                "end_line": f.end_line,
                "vulnerability_probability": round(p, 4),
                "vulnerable": p >= VULNERABLE_THRESHOLD,
                "risk_level": risk_level(p),
                "windows_analyzed": len(w),
                "dangerous_calls": f.dangerous_calls,
            }
            for f, p, w in zip(functions, probabilities, windows)
        ]
        flagged = sum(r["vulnerable"] for r in rows)

        return {
            "agent": self.name,
            "status": status,
            "repository": scan.repository,
            "model": "CodeBERT (DiverseVul)",
            # Une analyse incomplète ne permet pas de conclure à l'absence de faille.
            "vulnerable": (
                True if flagged else False if status == "completed" else None
            ),
            # Probabilité de la fonction la plus risquée du dépôt.
            "vulnerability_probability": (
                round(max(probabilities), 4) if probabilities else None
            ),
            "metrics": {
                "files_found": scan.files_found,
                "files_analyzed": scan.files_analyzed,
                "files_with_errors": len(scan.errors),
                "functions_analyzed": len(functions),
                "vulnerable_functions": flagged,
                "unsupported_files": len(scan.unsupported_files),
            },
            "functions": rows,
            "unsupported_files": scan.unsupported_files,
            "errors": scan.errors,
        }

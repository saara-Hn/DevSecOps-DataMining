"""Orchestrateur : coordonne les trois agents sur un dépôt de code.

Usage :
    python orchestrator.py CHEMIN_DU_DEPOT [--json]

Codes de sortie (exploités par la CI/CD) :
    0 PASS    1 BLOCK    2 NOT_READY ou erreur    3 REVIEW
"""

import argparse
import json
import sys
from datetime import datetime, timezone

from jsonschema import Draft202012Validator

from agents.decision_agent import DecisionAgent
from agents.quality_agent import QualityAgent
from agents.security_agent import SecurityAgent
from analysis.repository_analyzer import RepositoryScan, analyze_repository, extract_functions
from config import (
    DECISION_SCHEMA,
    EXIT_CODES,
    QUALITY_SCHEMA,
    RESULTS_DIR,
    SECURITY_SCHEMA,
)

SCHEMAS = {
    "quality": QUALITY_SCHEMA,
    "security": SECURITY_SCHEMA,
    "decision": DECISION_SCHEMA,
}


def validate(agent_name, result):
    """Vérifie qu'un résultat respecte son contrat JSON (lève ValidationError)."""
    schema = json.loads(SCHEMAS[agent_name].read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(result)


class Orchestrator:
    """Charge les modèles une seule fois et analyse autant de dépôts que voulu."""

    def __init__(self):
        self.quality = QualityAgent()
        self.security = SecurityAgent()
        self.decision = DecisionAgent()

    def analyze_path(self, path):
        return self._run(analyze_repository(path))

    def analyze_code(self, code, filename="code.c"):
        """Analyse un extrait de code saisi dans l'interface."""
        scan = RepositoryScan(repository=filename, files_found=1)
        try:
            functions, scan.total_nloc = extract_functions(code, filename)
            scan.functions.extend(functions)
            scan.files_analyzed = 1
            if not functions:
                scan.files_without_functions.append(filename)
        except ValueError as error:
            scan.errors.append({"file": filename, "error": str(error)})
        return self._run(scan)

    def _run(self, scan):
        quality = self.quality.analyze(scan)
        security = self.security.analyze(scan)
        validate("quality", quality)
        validate("security", security)

        decision = self.decision.analyze(quality, security)
        validate("decision", decision)

        return {
            "project": "Audit automatisé de vulnérabilités logicielles (DevSecOps)",
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "repository": scan.repository,
            "decision": decision["decision"],
            "exit_code": EXIT_CODES[decision["decision"]],
            "agents": {
                "quality": quality,
                "security": security,
                "decision": decision,
            },
        }


def save_results(result, directory=RESULTS_DIR):
    """Enregistre un fichier par agent et le résultat complet du pipeline."""
    directory.mkdir(parents=True, exist_ok=True)
    outputs = {
        **{f"{name}_result.json": r for name, r in result["agents"].items()},
        "pipeline_result.json": result,
    }
    for name, content in outputs.items():
        (directory / name).write_text(
            json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8"
        )


def print_summary(result):
    quality = result["agents"]["quality"]
    security = result["agents"]["security"]
    decision = result["agents"]["decision"]
    line = "=" * 64

    print(line)
    print(f"AUDIT DEVSECOPS - {result['repository']}")
    print(line)
    print(
        f"Agent 1 Qualité  : {quality['status']}, "
        f"{quality['metrics']['functions_analyzed']} fonction(s), "
        f"défaut max = {quality['defect_probability']}"
    )
    print(
        f"Agent 2 Sécurité : {security['status']}, "
        f"{security['metrics']['vulnerable_functions']} fonction(s) suspecte(s), "
        f"vulnérabilité max = {security['vulnerability_probability']}"
    )
    suspects = sorted(
        (f for f in security["functions"] if f["vulnerable"]),
        key=lambda f: -f["vulnerability_probability"],
    )
    for f in suspects[:10]:
        print(
            f"    - {f['file']}:{f['start_line']} {f['function']} "
            f"({f['vulnerability_probability']:.2f}, {f['risk_level']})"
        )
    for error in quality["errors"]:
        print(f"    ! {error['file']} : {error['error']}")

    print(f"Agent 3 Décision : risque = {decision['risk_probability']}")
    for rule in decision["rules"]:
        print(f"    - {rule}")
    for warning in decision["warnings"]:
        print(f"    ! {warning}")
    print(line)
    print(f"VERDICT : {decision['decision']} - {decision['reason']}")
    print(line)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Audit d'un dépôt C/C++ et décision de mise en production."
    )
    parser.add_argument("repository_path", help="Chemin du dépôt à analyser.")
    parser.add_argument("--json", action="store_true", help="Affiche le JSON complet.")
    args = parser.parse_args(argv)

    # Toute erreur interrompt le déploiement : jamais de PASS par défaut.
    try:
        result = Orchestrator().analyze_path(args.repository_path)
        save_results(result)
    except Exception as error:
        print(f"ERREUR DU PIPELINE : {error}", file=sys.stderr)
        return EXIT_CODES["NOT_READY"]

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print_summary(result)
    return result["exit_code"]


if __name__ == "__main__":
    sys.exit(main())

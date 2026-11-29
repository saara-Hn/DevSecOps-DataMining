"""Configuration centrale : tous les chemins et constantes partagés du projet.

Si un fichier est déplacé, seul ce module doit être modifié.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent

# --- Données ---------------------------------------------------------------
DATA_DIR = ROOT / "data"
KC1_DATASET = DATA_DIR / "kc1.csv"


def find_diversevul():
    """Retourne le fichier DiverseVul local (quel que soit son suffixe) ou None."""
    matches = sorted(DATA_DIR.glob("diversevul*.json"))
    return matches[0] if matches else None


# --- Modèles ---------------------------------------------------------------
MODELS_DIR = ROOT / "models"
QUALITY_MODEL = MODELS_DIR / "quality_random_forest.joblib"
SECURITY_MODEL = MODELS_DIR / "security_model"
DECISION_MODEL = MODELS_DIR / "decision_tree.joblib"

# --- Contrats JSON ---------------------------------------------------------
CONTRACTS_DIR = ROOT / "contracts"
QUALITY_SCHEMA = CONTRACTS_DIR / "quality_result.schema.json"
SECURITY_SCHEMA = CONTRACTS_DIR / "security_result.schema.json"
DECISION_SCHEMA = CONTRACTS_DIR / "decision_result.schema.json"

# --- Rapports --------------------------------------------------------------
EVALUATION_DIR = ROOT / "reports" / "evaluation"  # résultats d'entraînement
RESULTS_DIR = ROOT / "reports" / "results"        # résultats d'une analyse réelle

# --- Démonstration ---------------------------------------------------------
DEMO_DIR = ROOT / "demo_repositories"

# --- Périmètre de l'analyse ------------------------------------------------
# KC1 (C++) et DiverseVul (C/C++) : les deux modèles n'ont appris que ces langages.
SUPPORTED_EXTENSIONS = {
    ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh", ".hxx",
}

# Langages reconnus mais hors du domaine d'apprentissage : signalés, jamais notés.
UNSUPPORTED_SOURCE_EXTENSIONS = {
    ".py", ".java", ".cs", ".js", ".jsx", ".ts", ".tsx", ".go", ".rb",
    ".php", ".swift", ".rs", ".kt", ".scala", ".sh", ".ps1",
}

IGNORED_DIRS = {
    ".git", ".venv", "venv", "env", "node_modules", "__pycache__",
    "dist", "build", ".idea", ".vscode", ".next", "coverage",
}

# --- Agent 2 ---------------------------------------------------------------
SECURITY_MAX_TOKENS = 256     # longueur utilisée à l'entraînement de CodeBERT
SECURITY_STRIDE = 64          # recouvrement entre deux fenêtres
SECURITY_BATCH_SIZE = 16
VULNERABLE_THRESHOLD = 0.50
DEFECT_THRESHOLD = 0.50

# Fonctions C sans contrôle de taille ou exécutant une commande : leur présence
# durcit le verdict d'un cran (règle fixe, indépendante des modèles).
DANGEROUS_CALLS = {
    "gets", "strcpy", "strcat", "sprintf", "vsprintf", "system", "popen",
}

# --- Codes de sortie du pipeline (utilisés par la CI/CD) --------------------
EXIT_CODES = {"PASS": 0, "BLOCK": 1, "NOT_READY": 2, "REVIEW": 3}


import argparse
import json
from pathlib import Path

import lizard

PROJECT_ROOT = Path(__file__).resolve().parent

IGNORED_DIRS = {
    ".git", ".venv", "venv", "node_modules",
    "__pycache__", "dist", "build", ".idea",
    ".next", "coverage",
}

SUPPORTED_EXTENSIONS = {
    ".py", ".java", ".c", ".h", ".cpp", ".hpp",
    ".cc", ".cs", ".js", ".jsx", ".ts", ".tsx",
    ".go", ".rb", ".php", ".swift",
}


def find_source_files(root):
    files = []

    for path in root.rglob("*"):
        if not path.is_file():
            continue

        relative_parts = path.relative_to(root).parts

        if any(part in IGNORED_DIRS for part in relative_parts):
            continue

        if path.suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(path)

    return sorted(files)


def analyze_repository(root):
    results = []

    for path in find_source_files(root):
        try:
            info = lizard.analyze_file(str(path))

            functions = [
                {
                    "name": function.name,
                    "start_line": function.start_line,
                    "end_line": function.end_line,
                    "nloc": function.nloc,
                    "cyclomatic_complexity":
                        function.cyclomatic_complexity,
                    "parameter_count": function.parameter_count,
                    "token_count": function.token_count,
                }
                for function in info.function_list
            ]

            results.append({
                "file": str(path.relative_to(root)),
                "language_extension": path.suffix.lower(),
                "nloc": info.nloc,
                "function_count": len(functions),
                "average_cyclomatic_complexity":
                    info.average_cyclomatic_complexity,
                "functions": functions,
            })

        except Exception as error:
            results.append({
                "file": str(path.relative_to(root)),
                "error": str(error),
            })

    
    total_nloc = sum(
        item.get("nloc", 0)
        for item in results
        if "error" not in item
    )

    total_functions = sum(
        item.get("function_count", 0)
        for item in results
        if "error" not in item
    )

    complexities = [
        function["cyclomatic_complexity"]
        for item in results
        if "error" not in item
        for function in item.get("functions", [])
    ]

    high_complexity_functions = [
        {
            "file": item["file"],
            "function": function["name"],
            "complexity": function["cyclomatic_complexity"],
            "start_line": function["start_line"],
        }
        for item in results
        if "error" not in item
        for function in item.get("functions", [])
        if function["cyclomatic_complexity"] >= 10
    ]

    summary = {
        "files_analyzed": sum(
            1 for item in results if "error" not in item
        ),
        "files_with_errors": sum(
            1 for item in results if "error" in item
        ),
        "total_nloc": total_nloc,
        "total_functions": total_functions,
        "average_cyclomatic_complexity": (
            round(sum(complexities) / len(complexities), 2)
            if complexities else 0
        ),
        "high_complexity_functions": high_complexity_functions,
    }

    return {
        "repository": root.name,
        "repository_path": str(root),
        "files_found": len(results),
        "metrics_tool": "Lizard",
        "summary": summary,
        "files": results,
        "note": (
            "These are code-quality indicators, not security findings. "
            "Lizard metrics are not equivalent to the 21 KC1 features "
            "required by the Random Forest model."
        ),
    }



def main():
    parser = argparse.ArgumentParser(
        description="Analyse les metriques du code source."
    )
    parser.add_argument(
        "repository",
        nargs="?",
        default=str(PROJECT_ROOT),
        help="Chemin du repository a analyser.",
    )
    args = parser.parse_args()

    root = Path(args.repository).resolve()

    if not root.is_dir():
        parser.error(f"Dossier introuvable : {root}")

    report = analyze_repository(root)

    output = PROJECT_ROOT / "reports" / "repository_analysis.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Repository analyse : {root}")
    print(f"Fichiers analyses : {report['files_found']}")
    print(f"Rapport detaille : {output}")

    for item in report["files"]:
        if "error" in item:
            print(f"- {item['file']}: ERREUR - {item['error']}")
        else:
            print(
                f"- {item['file']}: "
                f"{item['function_count']} fonctions"
            )


if __name__ == "__main__":
    main()

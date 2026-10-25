
import json
import sys
from pathlib import Path

import lizard

ROOT = Path(__file__).resolve().parent

IGNORED_DIRS = {
    ".git", ".venv", "venv", "node_modules",
    "__pycache__", "dist", "build", ".idea",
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

        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        files.append(path)

    return sorted(files)


def analyze_repository():
    source_files = find_source_files(ROOT)
    results = []

    for path in source_files:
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
                "file": str(path.relative_to(ROOT)),
                "language_extension": path.suffix.lower(),
                "nloc": info.nloc,
                "function_count": len(functions),
                "average_cyclomatic_complexity":
                    info.average_cyclomatic_complexity,
                "functions": functions,
            })

        except Exception as error:
            results.append({
                "file": str(path.relative_to(ROOT)),
                "error": str(error),
            })

    report = {
        "repository": ROOT.name,
        "files_found": len(source_files),
        "metrics_tool": "Lizard",
        "files": results,
        "note": (
            "These are code metrics, not necessarily the "
            "21 features expected by the KC1 Random Forest."
        ),
    }

    output = ROOT / "reports" / "repository_analysis.json"
    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Fichiers analyses : {len(source_files)}")
    print(f"Rapport detaille : {output}")

    for item in results:
        print(
            f"- {item['file']}: "
            f"{item.get('function_count', 0)} fonctions"
        )


if __name__ == "__main__":
    analyze_repository()

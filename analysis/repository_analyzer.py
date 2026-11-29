"""Exploration d'un dépôt et extraction de ses fonctions C/C++ avec Lizard.

Les trois agents travaillent sur la même liste de fonctions produite ici :
Agent 1 et Agent 2 voient donc exactement le même code.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path

import lizard

from analysis.kc1_metrics import compute_kc1_metrics, strip_comments, tokenize
from config import (
    DANGEROUS_CALLS,
    IGNORED_DIRS,
    SUPPORTED_EXTENSIONS,
    UNSUPPORTED_SOURCE_EXTENSIONS,
)


@dataclass
class FunctionUnit:
    """Une fonction extraite du dépôt, unité d'analyse des agents."""

    file: str
    name: str
    start_line: int
    end_line: int
    code: str
    cyclomatic_complexity: int
    kc1_metrics: dict
    dangerous_calls: list


@dataclass
class RepositoryScan:
    """Résultat de l'exploration d'un dépôt."""

    repository: str
    functions: list = field(default_factory=list)
    files_found: int = 0
    files_analyzed: int = 0
    total_nloc: int = 0
    errors: list = field(default_factory=list)
    files_without_functions: list = field(default_factory=list)
    unsupported_files: list = field(default_factory=list)


def find_source_files(root):
    """Retourne (fichiers C/C++, fichiers source hors périmètre), triés.

    Les liens symboliques sont ignorés : un dépôt audité ne doit pas pouvoir
    faire lire des fichiers situés en dehors de lui.
    """
    supported, unsupported = [], []

    for folder, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = [
            d for d in dirs
            if d.lower() not in IGNORED_DIRS
            and not os.path.islink(os.path.join(folder, d))
        ]
        for name in names:
            path = Path(folder) / name
            if path.is_symlink():
                continue
            extension = path.suffix.lower()
            if extension in SUPPORTED_EXTENSIONS:
                supported.append(path)
            elif extension in UNSUPPORTED_SOURCE_EXTENSIONS:
                unsupported.append(path)

    return sorted(supported), sorted(unsupported)


def find_dangerous_calls(code):
    """Appels dangereux connus, hors commentaires et chaînes de caractères."""
    tokens = [t for t in tokenize(code) if t[0] != "comment"]
    return sorted({
        text for index, (kind, text) in enumerate(tokens[:-1])
        if kind == "name" and text in DANGEROUS_CALLS
        and tokens[index + 1][1] == "("
    })


def extract_functions(source, filename):
    """Extrait les fonctions d'un fichier. Retourne (fonctions, nloc).

    Lève ValueError si le fichier ne peut pas être analysé de façon fiable.
    """
    if "\x00" in source:
        raise ValueError("Fichier binaire ou illisible")

    source = source.replace("\r\n", "\n").replace("\r", "\n")
    info = lizard.analyze_file.analyze_source_code(filename, source)
    lines = source.split("\n")

    # Plusieurs fonctions sur une même ligne ne sont pas séparables par ligne :
    # on les fusionne en une seule unité plutôt que de les analyser en double.
    groups = []
    for function in sorted(
        info.function_list, key=lambda f: (f.start_line, f.end_line)
    ):
        if groups and function.start_line <= groups[-1]["end"]:
            group = groups[-1]
            group["names"].append(function.long_name.split("(")[0].strip())
            group["end"] = max(group["end"], function.end_line)
            group["ccn"] = max(group["ccn"], function.cyclomatic_complexity)
        else:
            groups.append({
                "names": [function.name],
                "start": function.start_line,
                "end": function.end_line,
                "ccn": function.cyclomatic_complexity,
            })

    functions = []
    for group in groups:
        code = "\n".join(lines[group["start"] - 1:group["end"]]).strip()
        functions.append(FunctionUnit(
            file=filename,
            name=", ".join(dict.fromkeys(group["names"])),
            start_line=group["start"],
            end_line=group["end"],
            code=code,
            cyclomatic_complexity=group["ccn"],
            kc1_metrics=compute_kc1_metrics(code),
            dangerous_calls=find_dangerous_calls(code),
        ))

    if not functions:
        texts = [t for kind, t in tokenize(strip_comments(source)) if kind == "op"]
        if texts.count("{") != texts.count("}"):
            raise ValueError("Aucune fonction reconnue et accolades déséquilibrées")

    return functions, info.nloc


def analyze_repository(root):
    """Explore un dépôt et retourne un RepositoryScan."""
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError(f"Dépôt introuvable : {root}")

    supported, unsupported = find_source_files(root)
    scan = RepositoryScan(
        repository=root.name,
        files_found=len(supported),
        unsupported_files=[p.relative_to(root).as_posix() for p in unsupported],
    )

    for path in supported:
        relative = path.relative_to(root).as_posix()
        try:
            source = path.read_text(encoding="utf-8-sig", errors="replace")
            functions, nloc = extract_functions(source, relative)
        except Exception as error:  # un fichier illisible ne doit pas tout arrêter
            scan.errors.append({"file": relative, "error": str(error)})
            continue

        scan.files_analyzed += 1
        scan.total_nloc += nloc
        scan.functions.extend(functions)
        if not functions:
            scan.files_without_functions.append(relative)

    return scan

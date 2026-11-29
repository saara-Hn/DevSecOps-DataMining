"""Outils communs aux tests."""

from analysis.repository_analyzer import RepositoryScan, extract_functions

SAFE = "int add(int a, int b)\n{\n    return a + b;\n}\n"
VULNERABLE = "void f(char *s)\n{\n    char d[5];\n    strcpy(d, s);\n}\n"


def scan_of(code, name="a.c"):
    functions, nloc = extract_functions(code, name)
    return RepositoryScan(
        repository="test", functions=functions, files_found=1,
        files_analyzed=1, total_nloc=nloc,
    )

"""Calcul des 21 métriques NASA/KC1 (McCabe + Halstead) d'une fonction C/C++.

C'est le pont entre le code source réel et le Random Forest entraîné sur KC1.

Les relations entre métriques ont été vérifiées sur kc1.csv (voir
tests/test_kc1_metrics.py) : n = total_Op + total_Opnd, v = n*log2(vocabulaire),
d = uniq_Op/2 * total_Opnd/uniq_Opnd, l = 1/d, i = v/d, e = v*d, b = v/3000,
t = e/18, branchCount = 2*v(g) - 1.

Limite : la NASA a utilisé un outil propriétaire dont les règles de comptage ne
sont pas publiées avec les données. Le découpage en opérateurs/opérandes est donc
une reconstruction, et ev(g) et iv(g) sont des approximations.
"""

import math
import re

FEATURES = [
    "loc", "v(g)", "ev(g)", "iv(g)", "n", "v", "l", "d", "i", "e", "b", "t",
    "lOCode", "lOComment", "lOBlank", "locCodeAndComment",
    "uniq_Op", "uniq_Opnd", "total_Op", "total_Opnd", "branchCount",
]

_TOKEN = re.compile(
    r"""
    (?P<comment>/\*.*?(?:\*/|\Z)|//[^\n]*)
  | (?P<string>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')
  | (?P<number>(?:0[xX][0-9a-fA-F]+|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)[uUlLfF]*)
  | (?P<name>[A-Za-z_]\w*)
  | (?P<op><<=|>>=|\.\.\.|->\*|->|\+\+|--|<<|>>|<=|>=|==|!=|&&|\|\||::|[-+*/%&|^]=|[-+*/%<>=!&|^~?:;,.(){}\[\]\#])
    """,
    re.VERBOSE | re.DOTALL,
)

# Fermetures : comptées avec leur ouverture.
_CLOSERS = {")", "}", "]"}

_KEYWORDS = set(
    "auto break case catch char class const continue default delete do double "
    "else enum extern float for goto if inline int long new operator private "
    "protected public register return short signed sizeof static struct switch "
    "template throw try typedef union unsigned using virtual void volatile "
    "while bool".split()
)

_DECISIONS = {"if", "for", "while", "case", "catch", "&&", "||", "?"}


def tokenize(code):
    """Retourne la liste (type, texte) des jetons C/C++, commentaires compris."""
    return [(m.lastgroup, m.group()) for m in _TOKEN.finditer(code)]


def strip_comments(code):
    """Remplace les commentaires par des espaces en conservant les lignes."""
    def blank(match):
        text = match.group()
        if match.lastgroup != "comment":
            return text
        return re.sub(r"[^\n]", " ", text)

    return _TOKEN.sub(blank, code)


def _body_tokens(tokens):
    """Jetons du corps de la fonction (après la première accolade)."""
    for index, (_, text) in enumerate(tokens):
        if text == "{":
            return tokens[index + 1:]
    return tokens


def _line_counts(code):
    clean = strip_comments(code).split("\n")
    original = code.split("\n")
    counts = {"code": 0, "comment": 0, "blank": 0, "both": 0}

    for before, after in zip(original, clean):
        has_code = bool(after.strip())
        has_comment = before.strip() != after.strip()
        if has_code and has_comment:
            counts["both"] += 1
        elif has_code:
            counts["code"] += 1
        elif has_comment:
            counts["comment"] += 1
        else:
            counts["blank"] += 1

    return counts


def _control_flow(tokens):
    """Calcule v(g), ev(g) et iv(g) sur les jetons sans commentaires."""
    texts = [text for _, text in tokens]
    cyclomatic = 1 + sum(text in _DECISIONS for text in texts)

    # ev(g) : sauts non structurés (goto, return anticipés, continue).
    returns = texts.count("return")
    jumps = texts.count("goto") + texts.count("continue") + max(0, returns - 1)
    essential = min(cyclomatic, 1 + jumps)

    # iv(g) : décisions, plafonnées par les appels qu'elles peuvent contrôler.
    calls = sum(
        kind == "name" and text not in _KEYWORDS
        and index + 1 < len(tokens) and tokens[index + 1][1] == "("
        for index, (kind, text) in enumerate(tokens)
    )
    design = min(cyclomatic, 1 + calls)

    return cyclomatic, essential, design


def compute_kc1_metrics(function_code):
    """Retourne un dictionnaire des 21 métriques attendues par le Random Forest."""
    code = function_code.replace("\r\n", "\n").strip("\n")
    tokens = [t for t in tokenize(code) if t[0] != "comment"]
    body = _body_tokens(tokens)

    operators, operands = [], []
    for kind, text in body:
        if kind in ("string", "number"):
            operands.append(text)
        elif kind == "name" and text not in _KEYWORDS:
            operands.append(text)
        elif text not in _CLOSERS:
            operators.append(text)

    total_op, total_opnd = len(operators), len(operands)
    uniq_op, uniq_opnd = len(set(operators)), len(set(operands))

    length = total_op + total_opnd
    vocabulary = uniq_op + uniq_opnd
    volume = length * math.log2(vocabulary) if vocabulary > 0 else 0.0
    difficulty = (uniq_op / 2) * (total_opnd / uniq_opnd) if uniq_opnd else 0.0
    level = 1 / difficulty if difficulty else 0.0
    intelligence = volume / difficulty if difficulty else 0.0
    effort = volume * difficulty

    cyclomatic, essential, design = _control_flow(tokens)
    lines = _line_counts(code)

    return {
        "loc": sum(lines.values()),
        "v(g)": cyclomatic,
        "ev(g)": essential,
        "iv(g)": design,
        "n": length,
        "v": volume,
        "l": level,
        "d": difficulty,
        "i": intelligence,
        "e": effort,
        "b": volume / 3000,
        "t": effort / 18,
        # KC1 : loc = lignes + 2, la signature et l'accolade finale sont exclues.
        "lOCode": max(0, lines["code"] - 2),
        "lOComment": lines["comment"],
        "lOBlank": lines["blank"],
        "locCodeAndComment": lines["both"],
        "uniq_Op": uniq_op,
        "uniq_Opnd": uniq_opnd,
        "total_Op": total_op,
        "total_Opnd": total_opnd,
        "branchCount": 2 * cyclomatic - 1,
    }

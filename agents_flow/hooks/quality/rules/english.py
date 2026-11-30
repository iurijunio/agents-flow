"""`english`: non-ASCII text in a name, comment or docstring. Runs only with `english = true`.

One finding per line; the symbol is empty, so the legacy compare counts them per file.
"""

import ast
import io
import logging
import tokenize

from agents_flow.formats.quality_rules import ENGLISH
from agents_flow.hooks.quality.model import Finding
from agents_flow.hooks.quality.rules.context import RuleInput

DOC_HOLDERS = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
NAMED_NODES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
LOGGER = logging.getLogger(__name__)


def docstrings(tree: ast.AST) -> list[tuple[int, str]]:
    """Line and text of each module, class and function docstring."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, DOC_HOLDERS) and node.body and isinstance(node.body[0], ast.Expr):
            value = node.body[0].value
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                found.append((value.lineno, value.value))
    return found


def comments(text: str) -> list[tuple[int, str]]:
    """Line and text of each comment."""
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, SyntaxError) as error:
        LOGGER.warning("agents-flow: comments not read for the english rule: %s", error)
        return []
    return [(token.start[0], token.string) for token in tokens if token.type == tokenize.COMMENT]


def identifiers(tree: ast.AST) -> list[tuple[int, str]]:
    """Line and text of each name, parameter, attribute, alias, keyword, function and class name."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            found.append((node.lineno, node.id))
        elif isinstance(node, NAMED_NODES):
            found.append((node.lineno, node.name))
        elif isinstance(node, ast.arg):
            found.append((node.lineno, node.arg))
        elif isinstance(node, ast.Attribute):
            found.append((node.lineno, node.attr))
        elif isinstance(node, ast.alias) and node.asname:
            found.append((node.lineno, node.asname))
        elif isinstance(node, ast.keyword) and node.arg:
            found.append((node.lineno, node.arg))
    return found


def check(source: RuleInput) -> list[Finding]:
    """One finding per line that holds non-ASCII text in a name, comment or docstring."""
    texts = docstrings(source.tree) + comments(source.text) + identifiers(source.tree)
    lines = sorted({line for line, text in texts if not text.isascii()})
    return [Finding(source.path, line, ENGLISH, 0, 0) for line in lines]

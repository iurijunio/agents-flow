"""`import-alias`: an import alias of 3 or fewer characters, except the conventional ones.

The symbol is the imported name.
"""

import ast

from agents_flow.formats.quality_rules import IMPORT_ALIAS
from agents_flow.hooks.quality.model import Finding
from agents_flow.hooks.quality.rules.context import RuleInput

ALLOWED_ALIASES = frozenset({"np", "pd", "pl", "plt"})
MAX_SHORT_LENGTH = 3
IMPORTS = (ast.Import, ast.ImportFrom)


def is_short(alias: ast.alias) -> bool:
    """True for an alias short enough to hide what it names."""
    name = alias.asname
    return bool(name) and len(name) <= MAX_SHORT_LENGTH and name not in ALLOWED_ALIASES


def check(source: RuleInput) -> list[Finding]:
    """One finding per short alias, at its import line."""
    return [
        Finding(source.path, node.lineno, IMPORT_ALIAS, 0, 0, alias.name)
        for node in ast.walk(source.tree)
        if isinstance(node, IMPORTS)
        for alias in node.names
        if is_short(alias)
    ]

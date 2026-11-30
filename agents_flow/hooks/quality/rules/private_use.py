"""`private-use`: a `_name` imported from another module, or `module._name` on an imported module.

Dunder names (`__version__`) are public. The symbol is the private name as written.
"""

import ast

from agents_flow.formats.quality_rules import PRIVATE_USE
from agents_flow.hooks.quality.model import Finding
from agents_flow.hooks.quality.rules.context import RuleInput

IMPORTS = (ast.Import, ast.ImportFrom)


def is_private(name: str) -> bool:
    """True for `_name`, false for `__dunder__` and public names."""
    return name.startswith("_") and not name.startswith("__")


def imported_modules(tree: ast.AST) -> set[str]:
    """Local names bound by imports (the first part of a dotted `import a.b`)."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, IMPORTS):
            names.update((alias.asname or alias.name).split(".")[0] for alias in node.names)
    return names


def private_names(node: ast.AST, modules: set[str]) -> list[str]:
    """Private names that the node imports, or the `module._name` it reads from an imported module."""
    if isinstance(node, ast.ImportFrom):
        return [alias.name for alias in node.names if is_private(alias.name)]
    if isinstance(node, ast.Attribute) and is_private(node.attr) and isinstance(node.value, ast.Name):
        return [f"{node.value.id}.{node.attr}"] if node.value.id in modules else []
    return []


def check(source: RuleInput) -> list[Finding]:
    """One finding per private name imported or read from another module."""
    modules = imported_modules(source.tree)
    return [
        Finding(source.path, node.lineno, PRIVATE_USE, 0, 0, name)
        for node in ast.walk(source.tree)
        for name in private_names(node, modules)
    ]

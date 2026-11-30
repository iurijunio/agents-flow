"""What every Python rule reads: the parsed file, its text, its limits, and the scopes of its nodes."""

import ast
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import PurePosixPath

from agents_flow.config.model import QualityConfig

FUNCTION_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPE_NODES = (*FUNCTION_NODES, ast.ClassDef)
TESTS_FOLDER = "tests"
TEST_PREFIX = "test_"


@dataclass(frozen=True)
class RuleInput:
    """One parsed Python file. `path` is project-relative with forward slashes."""

    path: str
    text: str
    tree: ast.Module
    limits: QualityConfig

    @property
    def lines(self) -> list[str]:
        """The text split into lines."""
        return self.text.splitlines()

    @property
    def is_test(self) -> bool:
        """True for a file in a `tests/` folder or named `test_*.py`."""
        path = PurePosixPath(self.path)
        return TESTS_FOLDER in path.parts[:-1] or path.name.startswith(TEST_PREFIX)


def scoped_nodes(tree: ast.AST, scope: str = "") -> Iterator[tuple[str, ast.AST]]:
    """Every node under `tree` with the qualified name of the class or function that holds it."""
    for child in ast.iter_child_nodes(tree):
        yield scope, child
        inner = qualified(scope, child.name) if isinstance(child, SCOPE_NODES) else scope
        yield from scoped_nodes(child, inner)


def qualified(scope: str, name: str) -> str:
    """`name` inside `scope` (`Class.method`), or `name` alone at module level."""
    return f"{scope}.{name}" if scope else name


def qualified_functions(tree: ast.AST) -> Iterator[tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]]:
    """Every function with its qualified name (`Class.method`, `outer.inner`)."""
    for scope, node in scoped_nodes(tree):
        if isinstance(node, FUNCTION_NODES):
            yield qualified(scope, node.name), node

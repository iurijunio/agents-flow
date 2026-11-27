"""The `formats` package is the neutral base: it imports nothing else of `agents_flow`."""

import ast
from pathlib import Path

import pytest

import agents_flow

PACKAGE_DIR = Path(agents_flow.__file__).parent


def imported_modules(path: Path) -> set[str]:
    """Every absolute module name that a file imports."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.add(node.module)
    return found


def package_imports(package: str) -> set[str]:
    """The `agents_flow` modules imported by the files of one subpackage."""
    files = (PACKAGE_DIR / package).rglob("*.py")
    return {name for path in files for name in imported_modules(path) if name.startswith("agents_flow.")}


def test_formats_imports_only_formats():
    outside = {name for name in package_imports("formats") if not name.startswith("agents_flow.formats.")}
    assert outside == set()


@pytest.mark.parametrize(
    ("package", "forbidden"),
    [
        ("hooks", "definitions"),
        ("skill_scripts", "definitions"),
        ("definitions", "hooks"),
        ("definitions", "skill_scripts"),
    ],
)
def test_format_users_do_not_import_each_other(package: str, forbidden: str):
    assert {
        name for name in package_imports(package) if name.startswith(f"agents_flow.{forbidden}.")
    } == set()

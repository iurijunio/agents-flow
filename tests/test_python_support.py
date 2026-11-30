"""The package parses as Python 3.11, the oldest version the installer and the hooks support."""

import ast
from pathlib import Path

from agents_flow.install.commands.detect import MIN_PYTHON

PACKAGE = Path(__file__).resolve().parents[1] / "agents_flow"


def test_package_parses_on_the_oldest_supported_python() -> None:
    failures = []
    for path in sorted(PACKAGE.rglob("*.py")):
        try:
            ast.parse(path.read_text(encoding="utf-8"), feature_version=MIN_PYTHON)
        except SyntaxError as error:
            failures.append(f"{path.relative_to(PACKAGE.parent).as_posix()}:{error.lineno}")
    assert failures == []

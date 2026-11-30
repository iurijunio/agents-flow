"""Project file helpers for the plan tests."""

from pathlib import Path


def put(root: Path, relative: str, text: str) -> None:
    """Write a project file with its exact text."""
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def read(root: Path, relative: str) -> str:
    """Exact text of a project file."""
    return (root / relative).read_bytes().decode("utf-8")

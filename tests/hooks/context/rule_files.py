"""Writers for path rule tests: vendored rules and a constitution inside a temporary project."""

from pathlib import Path

from agents_flow.config.paths import path_rules_folder

MIGRATIONS_BODY = "Add a new numbered migration.\nNever edit an applied migration."
CONSTITUTION = """# Constitution
- **C1** Python 3.13 only — check: pyproject.toml
- **C2** Queries go through the repository layer — check: reviewer — paths: src/db/**
- **C3** Old rule — removed — paths: src/**
"""


def write_rule(root: Path, name: str, paths: list[str], body: str) -> Path:
    """Write `.agents-flow/rules/<name>.md` as the renderer copies it."""
    folder = path_rules_folder(root)
    folder.mkdir(parents=True, exist_ok=True)
    globs = ", ".join(f'"{glob}"' for glob in paths)
    path = folder / f"{name}.md"
    path.write_text(f'+++\nname = "{name}"\npaths = [{globs}]\n+++\n\n{body}\n', encoding="utf-8")
    return path


def write_migrations_rule(root: Path) -> Path:
    """The migrations rule of the spec scenarios."""
    return write_rule(root, "migrations", ["**/migrations/**"], MIGRATIONS_BODY)


def write_constitution(root: Path, text: str = CONSTITUTION) -> None:
    """Write `docs/constitution.md`."""
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "constitution.md").write_text(text, encoding="utf-8")

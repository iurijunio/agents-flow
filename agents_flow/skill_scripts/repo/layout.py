"""Top folders, project rule files and migration folders of a repository."""

import os
from pathlib import Path

from agents_flow.hooks.context.constitution_format import CONSTITUTION_FILE
from agents_flow.skill_scripts.repo.file_scan import files_like, is_skipped

RULE_FILE_GLOBS = (
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    ".cursorrules",
    ".cursor/rules/*",
    ".github/copilot-instructions.md",
    CONSTITUTION_FILE,
    ".editorconfig",
    "ruff.toml",
    ".ruff.toml",
    "setup.cfg",
    "tox.ini",
    ".flake8",
    "mypy.ini",
    ".eslintrc*",
    "eslint.config.*",
    ".prettierrc*",
    ".pre-commit-config.yaml",
    ".golangci.yml",
    "rustfmt.toml",
)
MIGRATION_NAMES = frozenset({"migrations", "migration", "alembic", "migrate"})
MIGRATION_DEPTH = 4


def top_folders(root: Path) -> list[str]:
    """Folders at the root, without hidden, dependency and build output folders."""
    return sorted(path.name + "/" for path in root.iterdir() if path.is_dir() and not is_skipped(path.name))


def rule_files(root: Path) -> list[str]:
    """Agent instruction, constitution, editor and linter config files."""
    return files_like(root, *RULE_FILE_GLOBS)


def migration_folders(root: Path) -> list[str]:
    """Folders named like migration folders, at most `MIGRATION_DEPTH` levels deep."""
    found = []
    for folder, names, _ in os.walk(root):
        rel = Path(folder).relative_to(root)
        names[:] = sorted(name for name in names if not is_skipped(name))
        found.extend((rel / name).as_posix() + "/" for name in names if name in MIGRATION_NAMES)
        if len(rel.parts) + 1 >= MIGRATION_DEPTH:
            names[:] = []
    return sorted(found)

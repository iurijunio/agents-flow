"""Migration folder names, schema files and `contract_paths` matching: one source for every package.

A path is project-relative with forward slashes.
"""

from collections.abc import Iterable
from fnmatch import fnmatch
from pathlib import PurePosixPath

MIGRATION_FOLDERS = frozenset({"migrations", "migration", "migrate", "alembic"})
SCHEMA_FILES = frozenset({"schema.prisma", "db/schema.rb"})


def is_migration_path(path: str) -> bool:
    """True for a file inside a migration folder, or a known schema file."""
    in_folder = bool(set(PurePosixPath(path).parts[:-1]) & MIGRATION_FOLDERS)
    return in_folder or any(path == name or path.endswith("/" + name) for name in SCHEMA_FILES)


def matches_contract(path: str, patterns: Iterable[str]) -> bool:
    """True when the path matches a `contract_paths` pattern (glob, or a folder ending in '/')."""
    return any(path.startswith(item) if item.endswith("/") else fnmatch(path, item) for item in patterns)

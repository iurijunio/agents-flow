"""Which files the quality gate checks: code files by extension, minus the skipped paths.

Skipped: any `vendor/`, `node_modules/`, `dist/`, `build/` folder, migration paths and
`contract_paths` (`formats/migration_paths.py`), `.agents-flow/`, files the manifest lists as
kit-written. Lockfiles carry no code extension, so the extension filter drops them. Git-ignored
files are dropped by the engine (it asks git).
"""

from collections.abc import Iterable
from pathlib import PurePosixPath

from agents_flow.config.paths import DATA_FOLDER
from agents_flow.formats.migration_paths import is_migration_path, matches_contract

CODE_EXTENSIONS = frozenset(
    {
        "py", "js", "jsx", "mjs", "cjs", "ts", "tsx", "vue", "svelte", "go", "rs", "java", "kt", "kts",
        "scala", "swift", "c", "h", "cc", "cpp", "hpp", "cs", "rb", "php", "dart", "lua", "sh", "ps1",
    }
)  # fmt: skip
SKIPPED_FOLDERS = frozenset({"vendor", "node_modules", "dist", "build", DATA_FOLDER})


def clean_path(path: str) -> str:
    """Project-relative POSIX form: backslashes turned to `/`, a leading `./` removed."""
    return path.replace("\\", "/").removeprefix("./")


def is_code_path(path: str) -> bool:
    """True for a file whose extension is in the fixed code list."""
    return PurePosixPath(path).suffix.removeprefix(".").lower() in CODE_EXTENSIONS


def is_skipped(path: str, contract_paths: Iterable[str] = ()) -> bool:
    """True for a path the gate never checks, whatever git says."""
    pure = PurePosixPath(path)
    return (
        bool(set(pure.parts[:-1]) & SKIPPED_FOLDERS)
        or is_migration_path(path)
        or matches_contract(path, contract_paths)
    )


def checked_paths(
    paths: Iterable[str], contract_paths: Iterable[str], kit_files: frozenset[str]
) -> list[str]:
    """Code paths to check, in order and without repeats, before the git ignore filter."""
    contracts = tuple(contract_paths)
    found: dict[str, None] = {}
    for raw in paths:
        path = clean_path(raw)
        if is_code_path(path) and path not in kit_files and not is_skipped(path, contracts):
            found[path] = None
    return list(found)

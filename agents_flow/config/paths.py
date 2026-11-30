"""Where agents-flow keeps its own files and finds the project docs inside a target project."""

from pathlib import Path, PurePosixPath

DATA_FOLDER = ".agents-flow"
CONFIG_FILE = "config.toml"
STATE_FOLDER = "state"
RULES_FILE = "rules.toml"
PATH_RULES_FOLDER = "rules"
ROOT_MARKERS = (DATA_FOLDER, ".git")
DOCS_FOLDER = PurePosixPath("docs")
WORK_FOLDER = DOCS_FOLDER / "work"
WORK_SUFFIX = ".md"
HISTORY_DOC = DOCS_FOLDER / "history.md"
PRODUCT_DOC = DOCS_FOLDER / "product.md"
CONSTITUTION_DOC = DOCS_FOLDER / "constitution.md"
RUNTIME_FOLDER = PurePosixPath(DATA_FOLDER, "runtime")
RULES_COPY = PurePosixPath(DATA_FOLDER, RULES_FILE)
MANIFEST_FILE = PurePosixPath(DATA_FOLDER, "manifest.json")
MACHINE_FILE = PurePosixPath(DATA_FOLDER, STATE_FOLDER, "machine.json")


def find_project_root(start: Path) -> Path:
    """Return the nearest folder at or above `start` that holds a root marker, else `start`."""
    start = start.resolve()
    for folder in (start, *start.parents):
        if any((folder / marker).exists() for marker in ROOT_MARKERS):
            return folder
    return start


def config_path(root: Path) -> Path:
    """Path of the per-project config file."""
    return root / DATA_FOLDER / CONFIG_FILE


def state_folder(root: Path) -> Path:
    """Folder of the per-session hook state files (git-ignored)."""
    return root / DATA_FOLDER / STATE_FOLDER


def rules_path(root: Path) -> Path:
    """Copy of the permission rules that the hooks read."""
    return root / RULES_COPY


def manifest_path(root: Path) -> Path:
    """Manifest of what the kit owns in the project (committed)."""
    return root / MANIFEST_FILE


def machine_path(root: Path) -> Path:
    """Machine paths of the install (git-ignored)."""
    return root / MACHINE_FILE


def path_rules_folder(root: Path) -> Path:
    """Folder of the path-scoped rule sources that the `context/path_rules` hook reads."""
    return root / DATA_FOLDER / PATH_RULES_FOLDER


def active_work_files(root: Path) -> list[Path]:
    """Work files of the project (`docs/work/*.md`), sorted by name."""
    return sorted((root / WORK_FOLDER).glob("*" + WORK_SUFFIX))


def is_work_file(rel: str) -> bool:
    """True for a project-relative `docs/work/<name>.md` path."""
    path = PurePosixPath(rel)
    return path.parent == WORK_FOLDER and path.suffix == WORK_SUFFIX

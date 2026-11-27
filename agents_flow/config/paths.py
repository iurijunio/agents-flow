"""Where agents-flow keeps its own files inside a target project."""

from pathlib import Path

DATA_FOLDER = ".agents-flow"
CONFIG_FILE = "config.toml"
STATE_FOLDER = "state"
HOOKS_FOLDER = "hooks"
RULES_FILE = "rules.toml"
PATH_RULES_FOLDER = "rules"
ROOT_MARKERS = (DATA_FOLDER, ".git")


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


def hooks_folder(root: Path) -> Path:
    """Folder of the vendored hook code and its entry script."""
    return root / DATA_FOLDER / HOOKS_FOLDER


def rules_path(root: Path) -> Path:
    """Vendored copy of the permission rules that the decision gate reads."""
    return hooks_folder(root) / RULES_FILE


def path_rules_folder(root: Path) -> Path:
    """Folder of the path-scoped rule sources that the `context/path_rules` hook reads."""
    return root / DATA_FOLDER / PATH_RULES_FOLDER

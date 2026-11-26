"""Where agents-flow keeps its own files inside a target project."""

from pathlib import Path

DATA_FOLDER = ".agents-flow"
CONFIG_FILE = "config.toml"
STATE_FOLDER = "state"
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

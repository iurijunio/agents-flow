"""Apply a plan: check every path, write the files, write the manifest last."""

import stat
from pathlib import Path, PurePosixPath

from agents_flow.config.paths import MANIFEST_FILE
from agents_flow.install.manifest import clear_pending, write_pending
from agents_flow.install.plan.actions import CREATE, REMOVE, Action, Plan
from agents_flow.install.writer import resolve_inside

EXECUTABLE = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH


class StalePlanError(ValueError):
    """A file changed on disk after the plan was made."""


def apply_plan(root: Path, plan: Plan) -> list[Path]:
    """Apply every writing action and return the paths touched.

    All paths are checked, and must still hold the text the plan saw, before any write. Created
    shared files are recorded first and the manifest goes last, so a rerun after a failure is safe.
    """
    steps = [
        (action, resolve_inside(root, PurePosixPath(action.path))) for action in plan.actions if action.writes
    ]
    for action, path in steps:
        check_unchanged(action, path)
    steps.sort(key=lambda step: step[0].path == MANIFEST_FILE.as_posix())
    if plan.created:
        write_pending(root, plan.created)
    base = root.resolve()
    for action, path in steps:
        apply_action(action, path, base)
    clear_pending(root)
    return [path for _, path in steps]


def check_unchanged(action: Action, path: Path) -> None:
    """Raise StalePlanError when the file no longer holds the text the plan saw."""
    if action.kind == CREATE:
        stale = path.exists()
    elif action.before is None:
        return
    else:
        stale = not path.is_file() or path.read_bytes() != action.before.encode("utf-8")
    if stale:
        raise StalePlanError(f"{action.path} changed after the plan was made; plan again")


def apply_action(action: Action, path: Path, base: Path) -> None:
    """Write the exact text of a create or change; delete for a remove."""
    if action.kind == REMOVE:
        path.unlink(missing_ok=True)
        if not action.git_hook:
            prune_empty_folders(path.parent, base)
        return
    if action.after is None:
        raise ValueError(f"{action.kind} action for {action.path} has no text")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(action.after.encode("utf-8"))
    if action.git_hook:
        path.chmod(path.stat().st_mode | EXECUTABLE)


def prune_empty_folders(folder: Path, base: Path) -> None:
    """Delete empty folders from `folder` up to, not including, the project root."""
    while folder != base and folder.is_relative_to(base) and folder.is_dir() and not any(folder.iterdir()):
        folder.rmdir()
        folder = folder.parent

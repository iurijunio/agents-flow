"""List project files for the plan, never outside the target."""

from pathlib import Path, PurePosixPath

from agents_flow.install.writer import resolve_inside


def files_under(root: Path, relative: str) -> list[str]:
    """Project-relative paths of every file under a folder (or the file itself), sorted."""
    path = resolve_inside(root, PurePosixPath(relative))
    if path.is_file():
        return [relative]
    base = root.resolve()
    found = path.rglob("*") if path.is_dir() else ()
    return sorted(item.relative_to(base).as_posix() for item in found if item.is_file())

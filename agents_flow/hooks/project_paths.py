"""Paths as hook logic compares them: relative to the project root, with forward slashes."""

from pathlib import Path, PurePosixPath


def absolute(path: str, cwd: Path) -> Path:
    """The path resolved against the event's working folder."""
    candidate = Path(path)
    return candidate if candidate.is_absolute() else cwd / candidate


def relative(path: str, cwd: Path, root: Path) -> str:
    """Project-relative POSIX form of the path; a path outside the project keeps its full form."""
    full = absolute(path, cwd)
    try:
        return full.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:  # swallow: outside the project, compare the full path
        return full.as_posix()


def parts(path: str) -> tuple[str, ...]:
    """Folder and file names of a project-relative POSIX path."""
    return PurePosixPath(path).parts

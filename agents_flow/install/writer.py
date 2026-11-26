"""Write rendered files into a target project, never outside it."""

from pathlib import Path, PurePosixPath

from agents_flow.render.rendered import RenderedFile


def resolve_inside(target: Path, relative: PurePosixPath) -> Path:
    """Return the absolute path. Raise ValueError if it leaves the target."""
    root = target.resolve()
    path = (root / relative).resolve()
    if path == root or not path.is_relative_to(root):
        raise ValueError(f"{relative} is outside the target {root}")
    return path


def write_files(target: Path, files: list[RenderedFile]) -> list[Path]:
    """Write every file with LF line endings. Check all paths before writing any."""
    paths = [resolve_inside(target, file.path) for file in files]
    for path, file in zip(paths, files, strict=True):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(file.content, encoding="utf-8", newline="\n")
    return paths

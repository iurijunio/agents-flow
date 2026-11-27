"""The only files the skill scripts write: `docs/work/`, product, constitution and history docs.

Every write and delete goes through this module, which refuses any other path.
"""

from pathlib import Path, PurePosixPath

from agents_flow.hooks.context.constitution_format import CONSTITUTION_FILE
from agents_flow.hooks.context.work_file import WORK_FOLDER
from agents_flow.skill_scripts.common.errors import UsageError

PRODUCT_DOC = PurePosixPath("docs/product.md")
CONSTITUTION_DOC = PurePosixPath(CONSTITUTION_FILE)
HISTORY_DOC = PurePosixPath("docs/history.md")
WRITABLE_FILES = frozenset({PRODUCT_DOC, CONSTITUTION_DOC, HISTORY_DOC})
WRITABLE_FOLDER = PurePosixPath(WORK_FOLDER.as_posix())


class DocPathError(UsageError):
    """A script tried to write outside the allowed doc paths."""


def relative_doc(root: Path, path: Path) -> PurePosixPath:
    """The project-relative path of `path` with forward slashes; DocPathError outside the root."""
    try:
        return PurePosixPath(path.resolve().relative_to(root.resolve()).as_posix())
    except ValueError as error:
        raise DocPathError(f"{path} is outside the project") from error


def is_writable(rel: PurePosixPath) -> bool:
    """True for the allowed doc files and for files directly inside `docs/work/`."""
    return rel in WRITABLE_FILES or rel.parent == WRITABLE_FOLDER


def checked(root: Path, path: Path) -> Path:
    """Return `path` when a script may change it; raise DocPathError otherwise."""
    rel = relative_doc(root, path)
    if not is_writable(rel):
        raise DocPathError(f"skill scripts may not write {rel}")
    return path


def read_lines(path: Path) -> list[str]:
    """The lines of a doc; empty when the file does not exist."""
    text = read_text(path)
    return text.splitlines() if text is not None else []


def read_text(path: Path) -> str | None:
    """The text of a doc, or None when it does not exist; UsageError when it cannot be read."""
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise UsageError(f"cannot read {path.name}: {error}") from error


def write_lines(root: Path, path: Path, lines: list[str]) -> None:
    """Write the doc with LF line endings and a final newline."""
    target = checked(root, path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def delete_doc(root: Path, path: Path) -> None:
    """Delete a doc that the scripts may write."""
    checked(root, path).unlink()

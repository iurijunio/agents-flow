"""Edit check: a work file in `docs/work/` and `docs/product.md` must keep their format.

Rejected once for each set of faults, with every fault listed; a valid file passes with no text.
The format rules live in `agents_flow/formats/work_format.py` and `product_format.py`.
"""

from pathlib import Path

from agents_flow.config.paths import PRODUCT_DOC, WORK_FOLDER, active_work_files, is_work_file
from agents_flow.formats.product_format import product_faults
from agents_flow.formats.work_file import read_work_lines
from agents_flow.formats.work_format import work_file_faults
from agents_flow.hooks.checks.reject_once import reject_once_per_situation
from agents_flow.hooks.events import Decision, EventKind, HookEvent, ToolKind
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.project_paths import absolute, relative

REJECTED_KEY = "work_format_rejected"
PRODUCT = PRODUCT_DOC.as_posix()


def is_checked_doc(rel: str) -> bool:
    """True for a work file or the product document."""
    return is_work_file(rel) or rel == PRODUCT


def doc_faults(lines: list[str], rel: str, root: Path) -> list[str]:
    """Format faults of one checked document."""
    if rel != PRODUCT:
        return work_file_faults(lines)
    work_names = {path.name for path in active_work_files(root)}
    return product_faults(lines, work_names, WORK_FOLDER.as_posix())


def file_faults(path: Path, rel: str, root: Path) -> list[str]:
    """Format faults of one document, each prefixed with its path; none when unreadable."""
    lines = read_work_lines(path)
    return [f"{rel}: {fault}" for fault in doc_faults(lines, rel, root)] if lines is not None else []


def edited_docs(event: HookEvent, context: HookContext) -> list[tuple[Path, str]]:
    """Absolute and relative path of each edited checked document that still exists."""
    call = event.call
    if event.kind is not EventKind.POST_TOOL or call is None or call.kind is not ToolKind.EDIT:
        return []
    found = []
    for name in call.paths:
        path, rel = absolute(name, event.cwd), relative(name, event.cwd, context.root)
        if name not in call.deleted and is_checked_doc(rel) and path.is_file():
            found.append((path, rel))
    return found


def check_doc_format(event: HookEvent, context: HookContext) -> Decision:
    """Reject once with the list of faults when an edit breaks a checked document's format."""
    faults = [
        fault for path, rel in edited_docs(event, context) for fault in file_faults(path, rel, context.root)
    ]
    if not faults:
        return Decision.allow()
    reason = "\n".join(["Doc format rejected (once). Fix each fault:", *(f"- {fault}" for fault in faults)])
    return reject_once_per_situation(context.state, REJECTED_KEY, faults, reason)

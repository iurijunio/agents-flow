"""Edit check: a work file in `docs/work/` must keep its format.

Rejected once for each set of faults, with every fault listed; a valid file passes with no text.
The format rules live in `agents_flow/formats/work_format.py`.
"""

from pathlib import Path

from agents_flow.config.paths import is_work_file
from agents_flow.formats.work_file import read_work_lines
from agents_flow.formats.work_format import work_file_faults
from agents_flow.hooks.checks.reject_once import reject_once_per_situation
from agents_flow.hooks.events import Decision, EventKind, HookEvent, ToolKind
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.project_paths import absolute, relative

REJECTED_KEY = "work_format_rejected"


def file_faults(path: Path, rel: str) -> list[str]:
    """Format faults of one work file, each prefixed with its path; none when unreadable."""
    lines = read_work_lines(path)
    return [f"{rel}: {fault}" for fault in work_file_faults(lines)] if lines is not None else []


def edited_work_files(event: HookEvent, context: HookContext) -> list[tuple[Path, str]]:
    """Absolute and relative path of each edited work file that still exists."""
    call = event.call
    if event.kind is not EventKind.POST_TOOL or call is None or call.kind is not ToolKind.EDIT:
        return []
    found = []
    for name in call.paths:
        path, rel = absolute(name, event.cwd), relative(name, event.cwd, context.root)
        if name not in call.deleted and is_work_file(rel) and path.is_file():
            found.append((path, rel))
    return found


def check_work_file(event: HookEvent, context: HookContext) -> Decision:
    """Reject once with the list of faults when an edit breaks a work file's format."""
    faults = [fault for path, rel in edited_work_files(event, context) for fault in file_faults(path, rel)]
    if not faults:
        return Decision.allow()
    reason = "\n".join(
        ["Work file format rejected (once). Fix each fault:", *(f"- {fault}" for fault in faults)]
    )
    return reject_once_per_situation(context.state, REJECTED_KEY, faults, reason)

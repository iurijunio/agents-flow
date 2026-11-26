"""SessionStart: inject the goal, open tasks and last ledger entry of the active work file.

Dates and times are removed, so the injected text stays the same while the work state does.
"""

import logging
import re
from pathlib import Path

from agents_flow.hooks.context.work_file import active_work_files, goal, last_ledger_entry, open_tasks
from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext

TIMESTAMP = re.compile(
    r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?\b:?\s*"
    r"|(?<![\w:.])\d{1,2}:\d{2}(?::\d{2})?(?![\w:])\s*"
)
LOGGER = logging.getLogger(__name__)


def without_timestamps(text: str) -> str:
    """The text with every date and clock time removed."""
    return TIMESTAMP.sub("", text).strip()


def work_summary(relative: str, lines: list[str]) -> str:
    """The injected summary of one work file."""
    tasks = open_tasks(lines)
    parts = [
        f"Active work file: {relative}. Read it before you continue.",
        f"Goal: {goal(lines)}",
        f"Open tasks ({len(tasks)}):",
        *(f"- {task}" for task in tasks),
        f"Last ledger entry: {last_ledger_entry(lines) or 'none'}",
    ]
    return without_timestamps("\n".join(parts))


def relative_name(root: Path, path: Path) -> str:
    """The path relative to the root, with forward slashes."""
    return path.relative_to(root).as_posix()


def inject_work_state(event: HookEvent, context: HookContext) -> Decision:
    """Inject the state of the single active work file; ask to choose when there are several."""
    files = active_work_files(context.root)
    if not files:
        return Decision.allow()
    if len(files) > 1:
        names = ", ".join(relative_name(context.root, path) for path in files)
        return Decision.inject(f"Several active work files: {names}. Ask the user which one to resume.")
    try:
        lines = files[0].read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        LOGGER.warning("agents-flow: work file %s unreadable: %s", files[0], error)
        return Decision.allow()
    return Decision.inject(work_summary(relative_name(context.root, files[0]), lines))

"""PreCompact: append the changed files (from git) and the open tasks to the work file ledger.

No model runs. Without exactly one active work file, nothing is written.
"""

import datetime
import logging
import os
import tempfile
from pathlib import Path

from agents_flow.config.paths import active_work_files
from agents_flow.formats.work_file import open_tasks, with_ledger_entry
from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.repo_files import changed_files
from agents_flow.hooks.text_lists import short_list

TASK_TITLE_CAP = 60
FIELD_SEPARATOR = " — "
LOGGER = logging.getLogger(__name__)


def task_title(task: str) -> str:
    """The task text before its first field (` — `) or colon, cut at a word within TASK_TITLE_CAP."""
    title = task.split(FIELD_SEPARATOR, 1)[0].split(":", 1)[0].strip()
    if len(title) <= TASK_TITLE_CAP:
        return title
    return title[: TASK_TITLE_CAP + 1].rsplit(" ", 1)[0]


def snapshot_entry(changed: list[str], tasks: list[str], today: datetime.date) -> str:
    """One ledger line for the compaction."""
    return (
        f"- {today.isoformat()}: pre-compact snapshot. Changed files: {short_list(changed)}."
        f" Open tasks: {short_list([task_title(task) for task in tasks])}."
    )


def replace_text(path: Path, text: str) -> None:
    """Write the file through a temporary file in its folder, so a reader never sees half of it."""
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.stem, suffix=".partial")
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.replace(temporary, path)


def record_snapshot(event: HookEvent, context: HookContext) -> Decision:
    """Append the snapshot to the ledger of the single active work file; always allow."""
    files = active_work_files(context.root)
    if len(files) != 1:
        return Decision.allow()
    path = files[0]
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
        entry = snapshot_entry(list(changed_files(context.root)), open_tasks(lines), datetime.date.today())
        replace_text(path, "\n".join(with_ledger_entry(lines, entry)) + "\n")
    except (OSError, UnicodeDecodeError) as error:
        LOGGER.warning("agents-flow: ledger of %s not updated: %s", path, error)
    return Decision.allow()

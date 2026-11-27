"""Stop check: an autonomous run must not stop while open, non-parked tasks are left.

Rejected once for each set of open tasks, so a stop after progress is blocked again and a stop
without progress passes. Over the session size limit the stop passes, so the handoff can happen.
Only a session that asked for the run is held (`tracking/autonomous_run.py` records it); any
other session stops freely. OpenCode has no Stop hook that can block; there the text rule applies.
"""

from agents_flow.config.paths import active_work_files
from agents_flow.formats.work_file import is_autonomous, open_tasks, read_work_lines
from agents_flow.hooks.checks.reject_once import reject_once_per_situation
from agents_flow.hooks.checks.session_size import over_session_limit
from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.state import read_autonomous_requested

REJECTED_KEY = "autonomous_rejected"


def autonomous_open_tasks(context: HookContext) -> list[str]:
    """Open tasks of the single active work file when it is in autonomous mode; else none."""
    files = active_work_files(context.root)
    lines = read_work_lines(files[0]) if len(files) == 1 else None
    return open_tasks(lines) if lines is not None and is_autonomous(lines) else []


def check_autonomous_stop(event: HookEvent, context: HookContext) -> Decision:
    """Block the stop once while the autonomous run has open, non-parked tasks."""
    if not read_autonomous_requested(context.state):
        return Decision.allow()
    tasks = autonomous_open_tasks(context)
    if not tasks or over_session_limit(event, context):
        return Decision.allow()
    reason = (
        f"Stop rejected (once): autonomous mode, {len(tasks)} open tasks left."
        f" Continue the next open task: {tasks[0]}"
    )
    return reject_once_per_situation(context.state, REJECTED_KEY, tasks, reason)

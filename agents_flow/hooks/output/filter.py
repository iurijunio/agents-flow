"""PostToolUse filter for long shell output: keep errors, failures, the summary and the log path.

The full output goes to `.agents-flow/state/logs/`. The agent gets the replaced output (Codex
receives it through a block, an approved fallback). A log that cannot be written leaves the
output as it is.
"""

import hashlib
import logging
from pathlib import Path

from agents_flow.config.paths import state_folder
from agents_flow.hooks.events import Decision, HookEvent, ToolKind
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.output.rules import (
    KEPT_LINE_CAP,
    LOG_FOLDER,
    READ_LINE_CAP,
    SUMMARY_LINE_COUNT,
    is_file_read,
    is_important,
    is_search_command,
)

LOGGER = logging.getLogger(__name__)


def write_log(root: Path, session_id: str, output: str) -> Path:
    """Write the full output once per content and return its path relative to the root."""
    digest = hashlib.sha256(f"{session_id}\0{output}".encode()).hexdigest()[:16]
    folder = state_folder(root) / LOG_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{digest}.log"
    path.write_text(output, encoding="utf-8", newline="\n")
    return path.relative_to(root)


def important_lines(lines: list[str]) -> list[str]:
    """Error and failure lines in order, without repeats, at most KEPT_LINE_CAP."""
    kept: list[str] = []
    for line in lines:
        if is_important(line) and line not in kept:
            kept.append(line)
            if len(kept) == KEPT_LINE_CAP:
                break
    return kept


def compact(lines: list[str], log_path: Path) -> str:
    """The text the agent gets instead of the full output."""
    kept = important_lines(lines)
    summary = [line for line in lines if line.strip()][-SUMMARY_LINE_COUNT:]
    header = (
        f"[agents-flow] Output filtered: {len(lines)} lines, {len(kept)} error lines kept."
        f" Full log: {log_path.as_posix()}"
    )
    return "\n".join([header, *kept, "[agents-flow] Last lines:", *summary])


def line_cap(command: str, context: HookContext) -> int:
    """Lines a command may print unfiltered: READ_LINE_CAP for a file read, else the config cap."""
    return READ_LINE_CAP if is_file_read(command) else context.config.filter_line_cap


def filter_output(event: HookEvent, context: HookContext) -> Decision:
    """Replace shell output over its line cap with its compact form."""
    call = event.call
    if call is None or call.kind is not ToolKind.SHELL or is_search_command(call.command):
        return Decision.allow()
    lines = call.output.splitlines()
    if len(lines) <= line_cap(call.command, context):
        return Decision.allow()
    try:
        log_path = write_log(context.root, event.session_id, call.output)
    except OSError as error:
        LOGGER.warning("agents-flow: output log not written, output kept: %s", error)
        return Decision.allow()
    return Decision.replace_output(compact(lines, log_path))

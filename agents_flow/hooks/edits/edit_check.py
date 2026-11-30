"""Edit check: format, lint and the quality gate on each edited file, in one PostToolUse handler.

One handler, so a gate block keeps the format and lint reports in its reason. Quality findings
block (Claude, Codex); a tool that cannot block after a call gets the text added to the result.
"""

from agents_flow.hooks.edits.format_lint import check_file
from agents_flow.hooks.events import Decision, EventKind, HookEvent, ToolKind
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.project_paths import absolute, relative
from agents_flow.hooks.quality.gate_entry import gate_report


def edited_files(event: HookEvent, context: HookContext) -> list[tuple[str, str]]:
    """(name as given, project-relative path) of each edited file that still exists."""
    call = event.call
    if call is None:
        return []
    return [
        (name, relative(name, event.cwd, context.root))
        for name in call.paths
        if name not in call.deleted and absolute(name, event.cwd).is_file()
    ]


def check_edit(event: HookEvent, context: HookContext) -> Decision:
    """PostToolUse handler: block on quality findings, else inject the format and lint reports."""
    call = event.call
    if event.kind is not EventKind.POST_TOOL or call is None or call.kind is not ToolKind.EDIT:
        return Decision.allow()
    files = edited_files(event, context)
    reports = [
        report for name, rel in files for report in check_file(absolute(name, event.cwd), rel, context)
    ]
    quality = gate_report(context.root, context.config, [rel for _, rel in files])
    if quality:
        return Decision.block("\n\n".join([*reports, quality]))
    return Decision.inject("\n\n".join(reports)) if reports else Decision.allow()

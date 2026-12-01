"""Pre-tool gate: block a write or edit whose text would add a quality finding.

The post-tool check cannot block on OpenCode, which discards a decision after the call. Reading
the text before the call gives the same gate on every tool: the file is never written with a
violation. A call whose text cannot be known (a patch) still gets the post-tool check.
"""

from agents_flow.hooks.edits.proposal import proposed_text
from agents_flow.hooks.events import Decision, EventKind, HookEvent, ToolKind
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.project_paths import absolute, relative
from agents_flow.hooks.quality.gate_entry import gate_text


def check_write(event: HookEvent, context: HookContext) -> Decision:
    """PRE_TOOL handler: check the text of each write or edit and block on a finding."""
    call = event.call
    if event.kind is not EventKind.PRE_TOOL or call is None or call.kind is not ToolKind.EDIT:
        return Decision.allow()
    if not context.config.quality.enabled or not context.config.quality.before_write:
        return Decision.allow()
    reports: list[str] = []
    seen: set[str] = set()
    for name in call.paths:
        path = relative(name, event.cwd, context.root)
        if path in seen:
            continue
        seen.add(path)
        text = proposed_text(absolute(name, event.cwd), call)
        if text is None:
            continue
        report = gate_text(context.root, context.config, path, text)
        if report:
            reports.append(report)
    return Decision.block("\n\n".join(reports)) if reports else Decision.allow()

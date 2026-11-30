"""Stop check: the quality gate on every changed code file, so shell writes are caught too."""

from agents_flow.hooks.checks.quality_cap import capped_step
from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.quality.gate_entry import changed_code_paths, gate_report

BLOCKS_KEY = "quality_turn_blocks"


def check_quality_turn_end(event: HookEvent, context: HookContext) -> Decision:
    """Block the turn end on findings in changed code files, at most twice in a row."""
    if not context.config.quality.enabled:
        return Decision.allow()
    report = gate_report(context.root, context.config, changed_code_paths(context.root))
    count = context.state.get(BLOCKS_KEY, 0)
    step = capped_step(count if isinstance(count, int) else 0, report)
    context.state.set(BLOCKS_KEY, step.count)
    return step.decision

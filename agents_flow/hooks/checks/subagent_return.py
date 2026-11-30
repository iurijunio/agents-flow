"""One SubagentStop handler: the return envelope and the quality gate, texts joined (see `joined.py`)."""

from agents_flow.hooks.checks.envelope import check_envelope
from agents_flow.hooks.checks.joined import run_joined
from agents_flow.hooks.checks.quality_subagent import check_subagent_quality
from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext

SUBAGENT_STOP_CHECKS = (check_subagent_quality, check_envelope)


def check_subagent_return(event: HookEvent, context: HookContext) -> Decision:
    """Block with every rejection reason; else inject every text; else allow."""
    return run_joined(SUBAGENT_STOP_CHECKS, event, context)

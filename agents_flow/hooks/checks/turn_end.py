"""One Stop handler that runs every turn-end check and joins their texts (see `joined.py`)."""

from agents_flow.hooks.checks.autonomous_stop import check_autonomous_stop
from agents_flow.hooks.checks.joined import run_joined
from agents_flow.hooks.checks.junk import check_junk
from agents_flow.hooks.checks.quality_turn_end import check_quality_turn_end
from agents_flow.hooks.checks.response_size import check_response_size
from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext

TURN_END_CHECKS = (check_response_size, check_junk, check_quality_turn_end, check_autonomous_stop)


def check_turn_end(event: HookEvent, context: HookContext) -> Decision:
    """Block with every rejection reason; else inject every text; else allow."""
    return run_joined(TURN_END_CHECKS, event, context)

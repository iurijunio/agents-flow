"""One Stop handler that runs every turn-end check and joins their rejections.

The dispatcher keeps only the strongest decision. Two separate blocking handlers would lose one
reason while its "rejected once" flag is already set, so the checks share one handler.
"""

from agents_flow.hooks.checks.autonomous_stop import check_autonomous_stop
from agents_flow.hooks.checks.junk import check_junk
from agents_flow.hooks.checks.response_size import check_response_size
from agents_flow.hooks.events import Action, Decision, HookEvent
from agents_flow.hooks.handlers import HookContext, run_handler

TURN_END_CHECKS = (check_response_size, check_junk, check_autonomous_stop)


def check_turn_end(event: HookEvent, context: HookContext) -> Decision:
    """Block with every rejection reason, or allow when no check rejects."""
    decisions = [run_handler(check, event, context) for check in TURN_END_CHECKS]
    reasons = [decision.text for decision in decisions if decision.action is Action.BLOCK]
    return Decision.block("\n\n".join(reasons)) if reasons else Decision.allow()

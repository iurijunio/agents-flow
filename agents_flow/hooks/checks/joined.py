"""Run several checks of one event as one handler and join their texts.

The dispatcher keeps only the strongest decision. Two blocking handlers would lose one reason while
its "rejected once" flag is already set, so checks that may block on the same event share a handler.
"""

from collections.abc import Sequence

from agents_flow.hooks.events import Action, Decision, HookEvent
from agents_flow.hooks.handlers import Handler, HookContext, combine, run_handler

TEXT_SEPARATOR = "\n\n"


def run_joined(checks: Sequence[Handler], event: HookEvent, context: HookContext) -> Decision:
    """Block with every block reason joined; else the usual combine (injects keep `remember`)."""
    decisions = [run_handler(check, event, context) for check in checks]
    reasons = [decision.text for decision in decisions if decision.action is Action.BLOCK]
    return Decision.block(TEXT_SEPARATOR.join(reasons)) if reasons else combine(decisions)

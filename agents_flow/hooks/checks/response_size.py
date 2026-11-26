"""Stop check: the main agent's final message must stay under the response cap. Rejected once."""

from agents_flow.hooks.checks.reject_once import reject_once
from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext

REJECTED_KEY = "response_rejected"


def check_response_size(event: HookEvent, context: HookContext) -> Decision:
    """Reject a final message over `Config.response_char_cap` once."""
    size = len(event.text)
    cap = context.config.response_char_cap
    if size <= cap or event.repeated:
        context.state.set(REJECTED_KEY, False)
        return Decision.allow()
    reason = (
        f"Final message rejected (once): {size} characters; the cap is {cap}."
        " Send only the result, the blocker or the question. Do not describe your steps."
    )
    return reject_once(context.state, REJECTED_KEY, reason)

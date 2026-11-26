"""Add up the tokens of each model request into the session state (Codex PostModelRequest).

The session-size check reads the total with `state.read_tokens_used`.
"""

from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.state import TOKENS_USED_KEY, read_tokens_used


def add_tokens(event: HookEvent, context: HookContext) -> Decision:
    """Add the request's tokens to the session total; a corrupt total restarts from 0."""
    if event.tokens > 0:
        context.state.set(TOKENS_USED_KEY, (read_tokens_used(context.state) or 0) + event.tokens)
    return Decision.allow()

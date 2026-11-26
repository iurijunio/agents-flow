"""The "reject once" rule: a check blocks the first attempt and lets the second one pass.

The flag lives in the session state, so the second attempt passes even in a new hook process.
"""

from agents_flow.hooks.events import Decision
from agents_flow.hooks.state import SessionState


def reject_once(state: SessionState, key: str, reason: str) -> Decision:
    """Block and set the flag, or, when the flag is set, clear it and allow."""
    if state.get(key):
        state.set(key, False)
        return Decision.allow()
    state.set(key, True)
    return Decision.block(reason)

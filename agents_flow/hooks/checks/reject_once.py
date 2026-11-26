"""The "reject once" rule: a check blocks the first attempt and lets the second one pass.

The flag lives in the session state, so the second attempt passes even in a new hook process.
A check that rejects once per distinct situation uses `reject_once_per_situation`.
"""

import hashlib

from agents_flow.hooks.events import Decision
from agents_flow.hooks.state import SessionState

KEY_DIGEST_CHARS = 12
VALUE_SEPARATOR = "\n"


def reject_once(state: SessionState, key: str, reason: str) -> Decision:
    """Block and set the flag, or, when the flag is set, clear it and allow."""
    if state.get(key):
        state.set(key, False)
        return Decision.allow()
    state.set(key, True)
    return Decision.block(reason)


def situation_digest(values: list[str]) -> str:
    """A short digest that names one situation."""
    return hashlib.sha256(VALUE_SEPARATOR.join(values).encode("utf-8")).hexdigest()[:KEY_DIGEST_CHARS]


def reject_once_per_situation(state: SessionState, key: str, situation: list[str], reason: str) -> Decision:
    """Block when the situation differs from the last rejected one under `key`; else allow.

    One key per check holds the digest of the last rejected situation, so a new situation is
    blocked again and the state does not grow.
    """
    digest = situation_digest(situation)
    if state.get(key) == digest:
        return Decision.allow()
    state.set(key, digest)
    return Decision.block(reason)

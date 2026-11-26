"""Prompt check: over the session size limit, the agent must hand off to a new session.

The size is the state key `tokens_used` when an adapter fills it (Codex), else an estimate from
the transcript. The limit is `Config.session_token_limit`. The injected text is fixed, so it does
not break the prompt cache.
"""

import json
import logging
from pathlib import Path

from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.state import read_tokens_used

TAIL_BYTES = 262_144
CHARS_PER_TOKEN = 4
USAGE_KEYS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
HANDOFF = (
    "Session size is over the limit of {limit} tokens. Do not start new work."
    " Add a ledger entry to the active work file in docs/work/ with the state and the next step."
    " Then tell the user to open a new session (Claude Code: /clear, Codex: /new, OpenCode: /new)"
    " and to ask it to resume that work file."
)
LOGGER = logging.getLogger(__name__)


def usage_tokens(line: str) -> int | None:
    """Context size from the `message.usage` of one transcript line, or None."""
    try:
        entry = json.loads(line)
    except json.JSONDecodeError:  # swallow: a cut or foreign line carries no usage
        return None
    message = entry.get("message") if isinstance(entry, dict) else None
    usage = message.get("usage") if isinstance(message, dict) else None
    if not isinstance(usage, dict):
        return None
    return sum(value for key in USAGE_KEYS if isinstance(value := usage.get(key), int))


def transcript_tokens(path: Path | None) -> int | None:
    """Last reported usage in the transcript tail, else file size / CHARS_PER_TOKEN.

    The fallback counts the JSON wrapper too, so it overestimates; only transcripts without
    `message.usage` lines reach it.
    """
    if path is None or not path.is_file():
        return None
    try:
        size = path.stat().st_size
        with path.open("rb") as handle:
            handle.seek(max(0, size - TAIL_BYTES))
            tail = handle.read().decode("utf-8", errors="replace")
    except OSError as error:
        LOGGER.warning("agents-flow: transcript %s unreadable: %s", path, error)
        return None
    for line in reversed(tail.splitlines()):
        tokens = usage_tokens(line)
        if tokens is not None:
            return tokens
    return size // CHARS_PER_TOKEN


def session_tokens(event: HookEvent, context: HookContext) -> int | None:
    """Tokens used in this session, or None when nothing tells."""
    used = read_tokens_used(context.state)
    return used if used is not None else transcript_tokens(event.transcript)


def over_session_limit(event: HookEvent, context: HookContext) -> bool:
    """True when the session size is known and over `Config.session_token_limit`."""
    used = session_tokens(event, context)
    return used is not None and used > context.config.session_token_limit


def check_session_size(event: HookEvent, context: HookContext) -> Decision:
    """Inject the handoff instruction when the session is over the limit."""
    if not over_session_limit(event, context):
        return Decision.allow()
    return Decision.inject(HANDOFF.format(limit=context.config.session_token_limit))

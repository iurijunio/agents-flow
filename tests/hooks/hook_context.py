"""Builders for handler tests: a hook context and neutral events inside a temporary project."""

from pathlib import Path

from agents_flow.config.model import Config
from agents_flow.hooks.events import EventKind, HookEvent, ToolCall
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.state import SessionState

SESSION = "s1"


def make_context(root: Path, config: Config | None = None) -> HookContext:
    """A context with an empty state stored under `root`."""
    return HookContext(root, config or Config(), SessionState.load(root / ".agents-flow" / "state", SESSION))


def make_event(kind: EventKind, root: Path, **fields: object) -> HookEvent:
    """An event of `kind` in `root`; extra fields override the defaults."""
    return HookEvent(kind=kind, session_id=SESSION, cwd=root, **fields)


def post_tool(root: Path, call: ToolCall) -> HookEvent:
    """A PostToolUse event for `call`."""
    return make_event(EventKind.POST_TOOL, root, call=call)

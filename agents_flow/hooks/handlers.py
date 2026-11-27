"""Handler type, handler maps and the dispatch over them.

Each package of hook logic (`guards/`, `checks/`, `output/`, ...) exports its own handler map.
`agents_flow/hooks/registry.py` joins them; the runner dispatches over the joined map.
"""

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from agents_flow.config.model import Config
from agents_flow.hooks.events import Action, Decision, EventKind, HookEvent
from agents_flow.hooks.state import SessionState

LOGGER = logging.getLogger(__name__)
SEVERITY = {
    Action.ALLOW: 0,
    Action.INJECT: 1,
    Action.REWRITE: 2,
    Action.REPLACE_OUTPUT: 2,
    Action.ASK: 3,
    Action.APPEND_PROMPT: 3,
    Action.BLOCK: 4,
}


@dataclass(frozen=True)
class HookContext:
    """What a handler may use besides the event: project root, config and session state."""

    root: Path
    config: Config
    state: SessionState


Handler = Callable[[HookEvent, HookContext], Decision]
HandlerMap = Mapping[EventKind, tuple[Handler, ...]]


def merge_maps(*maps: HandlerMap) -> dict[EventKind, tuple[Handler, ...]]:
    """Join handler maps; handlers of one kind keep the order of the maps."""
    joined: dict[EventKind, tuple[Handler, ...]] = {}
    for handler_map in maps:
        for kind, handlers in handler_map.items():
            joined[kind] = joined.get(kind, ()) + tuple(handlers)
    return joined


def run_handler(handler: Handler, event: HookEvent, context: HookContext) -> Decision:
    """Run one handler. A handler that raises is logged and counts as allow (fail open)."""
    try:
        return handler(event, context)
    except Exception:  # swallow: logged; a broken check must not stop the user's tool
        LOGGER.exception("agents-flow: handler %s failed; it allows the call", handler.__name__)
        return Decision.allow()


def combine(decisions: list[Decision]) -> Decision:
    """Keep the most severe decision. Injected texts and their `remember` pairs join when inject wins."""
    strongest = max(decisions, key=lambda decision: SEVERITY[decision.action], default=Decision.allow())
    if strongest.action is not Action.INJECT:
        return strongest
    injects = [decision for decision in decisions if decision.action is Action.INJECT]
    remember = tuple(pair for decision in injects for pair in decision.remember)
    return Decision.inject("\n\n".join(decision.text for decision in injects), remember)


def remember_delivered(decision: Decision, state: SessionState) -> None:
    """Set the decision's `remember` pairs in the state when its injection reaches the agent."""
    if decision.action is Action.INJECT:
        for key, value in decision.remember:
            state.set(key, value)


def dispatch(event: HookEvent, context: HookContext, handlers: HandlerMap) -> Decision:
    """Run every handler of the event kind in order and combine their decisions."""
    return combine([run_handler(handler, event, context) for handler in handlers.get(event.kind, ())])

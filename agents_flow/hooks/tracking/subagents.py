"""Record which subagents run, for tools whose tool hooks do not name the acting agent (Codex).

SUBAGENT_START adds a run, SUBAGENT_STOP removes it. A run is keyed by `agent_id`, else by the
agent type. The value lives under `ACTIVE_SUBAGENTS_KEY`; `state.active_subagents` reads it.
"""

from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.state import ACTIVE_SUBAGENTS_KEY, read_active_runs


def run_key(event: HookEvent) -> str:
    """Key of one subagent run."""
    return event.agent_id or f"type:{event.agent or ''}"


def record_start(event: HookEvent, context: HookContext) -> Decision:
    """Add the starting subagent to the active runs."""
    runs = read_active_runs(context.state)
    runs[run_key(event)] = event.agent or ""
    context.state.set(ACTIVE_SUBAGENTS_KEY, runs)
    return Decision.allow()


def record_stop(event: HookEvent, context: HookContext) -> Decision:
    """Remove the stopping run; without an id, remove one run of the same agent type."""
    runs = read_active_runs(context.state)
    key = run_key(event)
    if key not in runs:
        key = next((run for run, kind in runs.items() if kind == (event.agent or "")), "")
    runs.pop(key, None)
    context.state.set(ACTIVE_SUBAGENTS_KEY, runs)
    return Decision.allow()

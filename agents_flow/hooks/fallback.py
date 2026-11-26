"""Degrade a decision that a tool cannot express to the closest one it can."""

from dataclasses import replace

from agents_flow.hooks.events import Action, Decision, HookEvent, ToolKind

NEXT_ACTION = {
    Action.ASK: Action.BLOCK,
    Action.APPEND_PROMPT: Action.BLOCK,
    Action.BLOCK: Action.INJECT,
    Action.REPLACE_OUTPUT: Action.INJECT,
    Action.REWRITE: Action.ALLOW,
    Action.INJECT: Action.ALLOW,
}


def can_express(event: HookEvent, action: Action, supported: frozenset[Action]) -> bool:
    """True when the tool supports the action for this event. A rewrite needs a shell call."""
    if action is Action.ALLOW:
        return True
    if action is Action.REWRITE and (event.call is None or event.call.kind is not ToolKind.SHELL):
        return False
    return action in supported


def degrade(event: HookEvent, decision: Decision, supported: frozenset[Action]) -> Decision:
    """Walk ask (or append prompt) -> block -> inject -> allow until the tool can express the decision."""
    while not can_express(event, decision.action, supported):
        decision = replace(decision, action=NEXT_ACTION[decision.action])
    return decision

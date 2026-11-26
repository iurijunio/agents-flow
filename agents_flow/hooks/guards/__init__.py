"""PreToolUse guards: decision gate, read guard, test guard and delegation brief guard."""

from agents_flow.hooks.events import EventKind
from agents_flow.hooks.guards.brief_guard import guard_brief
from agents_flow.hooks.guards.decision_gate import gate_decisions
from agents_flow.hooks.guards.read_guard import guard_reads
from agents_flow.hooks.guards.test_guard import guard_tests
from agents_flow.hooks.handlers import HandlerMap

HANDLERS: HandlerMap = {
    EventKind.PRE_TOOL: (gate_decisions, guard_reads, guard_tests, guard_brief),
}

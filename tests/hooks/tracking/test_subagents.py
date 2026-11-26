from agents_flow.hooks.events import EventKind
from agents_flow.hooks.state import active_subagents
from agents_flow.hooks.tracking import HANDLERS
from agents_flow.hooks.tracking.subagents import record_start, record_stop
from tests.hooks.hook_context import make_context, make_event


def start(root, agent, agent_id=""):
    return make_event(EventKind.SUBAGENT_START, root, agent=agent, agent_id=agent_id)


def stop(root, agent, agent_id=""):
    return make_event(EventKind.SUBAGENT_STOP, root, agent=agent, agent_id=agent_id)


def test_start_and_stop_by_run_id(tmp_path):
    context = make_context(tmp_path)
    record_start(start(tmp_path, "verifier", "a1"), context)
    record_start(start(tmp_path, "scout", "a2"), context)
    assert active_subagents(context.state) == ("scout", "verifier")
    record_stop(stop(tmp_path, "scout", "a2"), context)
    assert active_subagents(context.state) == ("verifier",)


def test_stop_without_id_removes_one_run_of_the_type(tmp_path):
    context = make_context(tmp_path)
    record_start(start(tmp_path, "verifier", "a1"), context)
    record_start(start(tmp_path, "verifier", "a2"), context)
    record_stop(stop(tmp_path, "verifier"), context)
    assert active_subagents(context.state) == ("verifier",)


def test_handlers_track_start_and_stop():
    assert record_start in HANDLERS[EventKind.SUBAGENT_START]
    assert record_stop in HANDLERS[EventKind.SUBAGENT_STOP]

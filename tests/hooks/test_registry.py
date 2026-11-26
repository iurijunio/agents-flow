from agents_flow.hooks.events import EventKind
from agents_flow.hooks.registry import HANDLERS


def test_registry_covers_every_event_kind():
    assert set(HANDLERS) == set(EventKind)


def test_tracking_runs_before_guards():
    names = [handler.__module__ for handler in HANDLERS[EventKind.PRE_TOOL]]
    tracking = [i for i, name in enumerate(names) if ".tracking." in name]
    guards = [i for i, name in enumerate(names) if ".guards." in name]
    assert not tracking or max(tracking) < min(guards)

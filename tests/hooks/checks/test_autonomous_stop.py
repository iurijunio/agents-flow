from pathlib import Path

from agents_flow.config.model import Config
from agents_flow.hooks.checks.autonomous_stop import check_autonomous_stop
from agents_flow.hooks.events import Action, Decision, EventKind
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.state import AUTONOMOUS_REQUESTED_KEY, TOKENS_USED_KEY
from tests.hooks.context.work_text import D3_WORK, WORK, write_work
from tests.hooks.hook_context import make_context, make_event

LIMIT = 1000
NEXT = "- [x] T2 - Done.\n- [ ] T4 - Next."


def stop(context: HookContext, root: Path, asked: bool = True) -> Decision:
    if asked:
        context.state.set(AUTONOMOUS_REQUESTED_KEY, True)
    return check_autonomous_stop(make_event(EventKind.STOP, root), context)


def test_session_that_did_not_ask_for_the_run_stops_freely(tmp_path: Path) -> None:
    write_work(tmp_path, text=D3_WORK)
    assert stop(make_context(tmp_path), tmp_path, asked=False).action is Action.ALLOW


def test_open_task_blocks_once(tmp_path: Path) -> None:
    write_work(tmp_path, text=D3_WORK)
    context = make_context(tmp_path)
    first = stop(context, tmp_path)
    assert first.action is Action.BLOCK
    assert "Continue the next open task: T2 - Open task." in first.text
    assert stop(context, tmp_path).action is Action.ALLOW


def test_progress_blocks_again(tmp_path: Path) -> None:
    write_work(tmp_path, text=D3_WORK)
    context = make_context(tmp_path)
    assert stop(context, tmp_path).action is Action.BLOCK
    write_work(tmp_path, text=D3_WORK.replace("- [ ] T2 - Open task.", NEXT))
    assert "T4 - Next." in stop(context, tmp_path).text


def test_only_parked_tasks_left_allows(tmp_path: Path) -> None:
    write_work(tmp_path, text=D3_WORK.replace("- [ ] T2", "- [x] T2"))
    assert stop(make_context(tmp_path), tmp_path).action is Action.ALLOW


def test_not_autonomous_allows(tmp_path: Path) -> None:
    write_work(tmp_path, text=WORK)
    assert stop(make_context(tmp_path), tmp_path).action is Action.ALLOW


def test_session_limit_allows(tmp_path: Path) -> None:
    write_work(tmp_path, text=D3_WORK)
    context = make_context(tmp_path, Config(session_token_limit=LIMIT))
    context.state.set(TOKENS_USED_KEY, LIMIT + 1)
    assert stop(context, tmp_path).action is Action.ALLOW

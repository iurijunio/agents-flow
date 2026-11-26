from pathlib import Path

from agents_flow.hooks.checks.reject_once import reject_once, reject_once_per_situation
from agents_flow.hooks.events import Action
from tests.hooks.hook_context import make_context


def test_first_call_blocks_second_passes_third_blocks(tmp_path: Path) -> None:
    state = make_context(tmp_path).state
    actions = [reject_once(state, "key", "why").action for _ in range(3)]
    assert actions == [Action.BLOCK, Action.ALLOW, Action.BLOCK]


def test_block_carries_the_reason(tmp_path: Path) -> None:
    assert reject_once(make_context(tmp_path).state, "key", "why").text == "why"


def test_each_new_situation_blocks_once(tmp_path: Path) -> None:
    state = make_context(tmp_path).state
    situations = [["a"], ["a"], ["b"], ["a"]]
    actions = [reject_once_per_situation(state, "key", values, "why").action for values in situations]
    assert actions == [Action.BLOCK, Action.ALLOW, Action.BLOCK, Action.BLOCK]
    assert isinstance(state.get("key"), str)

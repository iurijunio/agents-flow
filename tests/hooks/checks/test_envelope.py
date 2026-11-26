from pathlib import Path

from agents_flow.config.model import DEFAULT_ENVELOPE_CHAR_CAP as CHAR_CAP
from agents_flow.config.model import Config
from agents_flow.hooks.checks.envelope import (
    UNCHECKED_KEY,
    check_envelope,
    envelope_problems,
    result_lines,
)
from agents_flow.hooks.events import Action, EventKind, HookEvent
from tests.hooks.hook_context import make_context, make_event

RESULT_FACTS = 7
GOOD = "STATUS: done\nRESULT:\nTests pass.\nEVIDENCE: tests/x.py:3\nDECISION_NEEDED: none\n"


def stop(root: Path, text: str, agent: str = "scout", repeated: bool = False) -> HookEvent:
    return make_event(EventKind.SUBAGENT_STOP, root, agent=agent, text=text, repeated=repeated)


def test_good_envelope_has_no_problems() -> None:
    assert envelope_problems(GOOD, CHAR_CAP) == []


def test_missing_fields_are_listed() -> None:
    problems = envelope_problems("RESULT: x\n", CHAR_CAP)
    assert problems == ["STATUS line with done, blocked or failed", "EVIDENCE field", "DECISION_NEEDED field"]


def test_bad_status_value_is_a_problem() -> None:
    assert "STATUS line" in envelope_problems(GOOD.replace("done", "ok"), CHAR_CAP)[0]


def test_result_over_five_lines_is_a_problem() -> None:
    text = GOOD.replace("Tests pass.", "\n".join(f"fact {n}" for n in range(RESULT_FACTS)))
    assert result_lines(text) == RESULT_FACTS
    assert envelope_problems(text, CHAR_CAP) == ["RESULT has 7 lines; the cap is 5"]


def test_return_over_the_char_cap_is_a_problem() -> None:
    assert envelope_problems(GOOD + "x" * CHAR_CAP, CHAR_CAP)[-1].startswith("return has")


def test_good_return_passes(tmp_path: Path) -> None:
    assert check_envelope(stop(tmp_path, GOOD), make_context(tmp_path)).action is Action.ALLOW


def test_bad_return_is_rejected_once_then_marked_unchecked(tmp_path: Path) -> None:
    context = make_context(tmp_path)
    first = check_envelope(stop(tmp_path, "I did it."), context)
    second = check_envelope(stop(tmp_path, "I did it."), context)
    assert first.action is Action.BLOCK
    assert "STATUS" in first.text
    assert second.action is Action.ALLOW
    assert context.state.get(UNCHECKED_KEY) == {"scout": 1}


def test_repeated_stop_passes_and_is_marked_unchecked(tmp_path: Path) -> None:
    context = make_context(tmp_path)
    assert check_envelope(stop(tmp_path, "bad", repeated=True), context).action is Action.ALLOW
    assert context.state.get(UNCHECKED_KEY) == {"scout": 1}


def test_flag_is_per_agent(tmp_path: Path) -> None:
    context = make_context(tmp_path)
    check_envelope(stop(tmp_path, "bad"), context)
    assert check_envelope(stop(tmp_path, "bad", agent="verifier"), context).action is Action.BLOCK


def test_char_cap_comes_from_the_config(tmp_path: Path) -> None:
    context = make_context(tmp_path, Config(envelope_char_cap=10))
    decision = check_envelope(stop(tmp_path, GOOD), context)
    assert decision.action is Action.BLOCK
    assert "the cap is 10" in decision.text

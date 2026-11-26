import json
from pathlib import Path

from agents_flow.config.model import Config
from agents_flow.hooks.checks.session_size import (
    check_session_size,
    transcript_tokens,
    usage_tokens,
)
from agents_flow.hooks.events import Action, EventKind
from agents_flow.hooks.state import TOKENS_USED_KEY
from tests.hooks.hook_context import make_context, make_event

USAGE_TOTAL = 100
USAGE = {
    "input_tokens": 10,
    "cache_read_input_tokens": 80,
    "cache_creation_input_tokens": 5,
    "output_tokens": 5,
}


def write_transcript(path: Path, *entries: object) -> Path:
    path.write_text("\n".join(json.dumps(entry) for entry in entries) + "\n", encoding="utf-8")
    return path


def test_usage_tokens_sums_the_usage_fields() -> None:
    assert usage_tokens(json.dumps({"message": {"usage": USAGE}})) == USAGE_TOTAL


def test_usage_tokens_ignores_other_lines() -> None:
    assert usage_tokens("not json") is None
    assert usage_tokens(json.dumps({"type": "user"})) is None


def test_transcript_tokens_takes_the_last_usage(tmp_path: Path) -> None:
    first = {"message": {"usage": {"input_tokens": 1}}}
    path = write_transcript(tmp_path / "t.jsonl", first, {"message": {"usage": USAGE}}, {"type": "user"})
    assert transcript_tokens(path) == USAGE_TOTAL


def test_transcript_without_usage_is_estimated_from_size(tmp_path: Path) -> None:
    path = tmp_path / "t.jsonl"
    path.write_text("x" * (USAGE_TOTAL * 4), encoding="utf-8")
    assert transcript_tokens(path) == USAGE_TOTAL


def test_missing_transcript_gives_none(tmp_path: Path) -> None:
    assert transcript_tokens(None) is None
    assert transcript_tokens(tmp_path / "none.jsonl") is None


def test_state_tokens_over_the_limit_inject_the_handoff(tmp_path: Path) -> None:
    context = make_context(tmp_path, Config(session_token_limit=50))
    context.state.set(TOKENS_USED_KEY, 51)
    decision = check_session_size(make_event(EventKind.PROMPT, tmp_path), context)
    assert decision.action is Action.INJECT
    assert "limit of 50 tokens" in decision.text
    assert "/clear" in decision.text


def test_text_does_not_change_with_the_size(tmp_path: Path) -> None:
    context = make_context(tmp_path, Config(session_token_limit=50))
    texts = set()
    for used in (60, 900):
        context.state.set(TOKENS_USED_KEY, used)
        texts.add(check_session_size(make_event(EventKind.PROMPT, tmp_path), context).text)
    assert len(texts) == 1


def test_transcript_is_used_without_state(tmp_path: Path) -> None:
    path = write_transcript(tmp_path / "t.jsonl", {"message": {"usage": USAGE}})
    context = make_context(tmp_path, Config(session_token_limit=99))
    event = make_event(EventKind.PROMPT, tmp_path, transcript=path)
    assert check_session_size(event, context).action is Action.INJECT


def test_under_the_limit_or_unknown_passes(tmp_path: Path) -> None:
    context = make_context(tmp_path)
    assert check_session_size(make_event(EventKind.PROMPT, tmp_path), context).action is Action.ALLOW
    context.state.set(TOKENS_USED_KEY, 10)
    assert check_session_size(make_event(EventKind.PROMPT, tmp_path), context).action is Action.ALLOW

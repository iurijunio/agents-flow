import hashlib
import json

import pytest

from agents_flow.hooks.state import (
    ACTIVE_SUBAGENTS_KEY,
    STATE_FORMAT,
    TOKENS_USED_KEY,
    SessionState,
    StateLockError,
    active_subagents,
    read_active_runs,
    read_tokens_used,
    state_file,
)


def test_missing_state_is_empty_and_save_writes_only_after_a_change(tmp_path):
    state = SessionState.load(tmp_path, "abc123")
    assert state.get("failures", 0) == 0
    state.save()
    assert not state.path.exists()
    failures = 2
    state.set("failures", failures)
    state.save()
    assert json.loads(state.path.read_text(encoding="utf-8")) == {
        "format": STATE_FORMAT,
        "values": {"failures": failures},
    }
    assert SessionState.load(tmp_path, "abc123").get("failures") == failures


def test_setting_the_same_value_is_not_a_change(tmp_path):
    state = SessionState(tmp_path / "s.json", {"a": 1})
    state.set("a", 1)
    assert state.changed is False


def test_unsafe_session_id_becomes_a_hash(tmp_path):
    path = state_file(tmp_path, "../../etc/passwd")
    assert path.parent == tmp_path
    assert path.stem == hashlib.sha256(b"../../etc/passwd").hexdigest()


def test_corrupt_or_foreign_state_starts_empty(tmp_path, caplog):
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "old.json").write_text('{"format": 99, "values": {"a": 1}}', encoding="utf-8")
    assert SessionState.load(tmp_path, "bad").values == {}
    assert SessionState.load(tmp_path, "old").values == {}
    assert "unreadable" in caplog.text
    assert "unknown format" in caplog.text


def test_save_leaves_no_temporary_file(tmp_path):
    state = SessionState.load(tmp_path / "state", "s1")
    state.set("k", "v")
    state.save()
    assert sorted(path.name for path in (tmp_path / "state").iterdir()) == ["s1.json"]


def test_save_merges_with_changes_from_a_parallel_hook(tmp_path):
    first = SessionState.load(tmp_path, "s1")
    second = SessionState.load(tmp_path, "s1")
    first.set("a", 1)
    second.set("b", 2)
    first.save()
    second.save()
    assert SessionState.load(tmp_path, "s1").values == {"a": 1, "b": 2}


def test_held_lock_raises(tmp_path, monkeypatch):
    monkeypatch.setattr("agents_flow.hooks.state.LOCK_WAIT_SECONDS", 0.0)
    state = SessionState.load(tmp_path, "s1")
    state.set("a", 1)
    (tmp_path / "s1.json.lock").write_text("", encoding="utf-8")
    with pytest.raises(StateLockError):
        state.save()


def test_shared_readers_ignore_corrupt_values(tmp_path):
    state = SessionState(tmp_path / "s.json", {TOKENS_USED_KEY: True, ACTIVE_SUBAGENTS_KEY: ["x"]})
    assert (read_tokens_used(state), read_active_runs(state), active_subagents(state)) == (None, {}, ())


def test_shared_readers(tmp_path):
    tokens = 9
    runs = {"a2": "verifier", "a1": "scout"}
    state = SessionState(tmp_path / "s.json", {TOKENS_USED_KEY: tokens, ACTIVE_SUBAGENTS_KEY: runs})
    assert (read_tokens_used(state), active_subagents(state)) == (tokens, ("scout", "verifier"))

from pathlib import Path

import pytest

from agents_flow.definitions.model import Tier
from agents_flow.definitions.rules import (
    AGENT_KEYS,
    MAX_DESCRIPTION_LENGTH,
    check_choice,
    check_description,
    check_keys,
    check_name,
    check_partials,
    validate_fields,
)


def valid_fields() -> dict[str, object]:
    return {"name": "agent", "description": "Does things.", "tier": "fast", "access": "shell", "partials": []}


def test_valid_fields_have_no_issues(tmp_path: Path):
    assert validate_fields(valid_fields(), "agent", tmp_path) == []


def test_missing_and_unknown_keys_are_reported():
    fields = valid_fields()
    del fields["tier"]
    fields["model"] = "x"
    assert check_keys(fields, AGENT_KEYS) == ["tier: required key is missing", "model: unknown key"]


@pytest.mark.parametrize("value", ["Agent", "a_b", "", "a" * 65, 7])
def test_bad_names_are_rejected(value: object):
    assert check_name(value, "agent")[0].startswith("name: must be")


def test_name_must_equal_stem():
    assert "file stem 'other'" in check_name("agent", "other")[0]


def test_description_limits():
    assert check_description("ok") == []
    assert check_description("  ") != []
    assert check_description("x" * MAX_DESCRIPTION_LENGTH) == []
    assert "max" in check_description("x" * (MAX_DESCRIPTION_LENGTH + 1))[0]


def test_choice_lists_allowed_values():
    assert check_choice("tier", "fast", Tier) == []
    assert check_choice("tier", "huge", Tier) == ["tier: 'huge' is not one of fast, default, strong"]


def test_partials_must_exist(tmp_path: Path):
    (tmp_path / "style.md").write_text("Style.", encoding="utf-8")
    assert check_partials(["style"], tmp_path) == []
    assert "has no file" in check_partials(["missing"], tmp_path)[0]


@pytest.mark.parametrize("value", ["style", ["../escape"], [3]])
def test_partials_must_be_a_list_of_names(value: object, tmp_path: Path):
    assert check_partials(value, tmp_path) != []


def test_validate_collects_every_issue(tmp_path: Path):
    fields = {"name": "Bad", "description": "", "tier": "x", "access": "y", "partials": ["nope"], "extra": 1}
    issues = validate_fields(fields, "bad", tmp_path)
    keys = [issue.split(":")[0] for issue in issues]
    assert keys == ["extra", "name", "description", "tier", "access", "partials"]

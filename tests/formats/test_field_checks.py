import pytest

from agents_flow.formats.field_checks import check_keys, check_name


def test_missing_and_unknown_keys_are_reported():
    fields = {"name": "agent", "model": "x"}
    assert check_keys(fields, ("name", "tier")) == ["tier: required key is missing", "model: unknown key"]


def test_optional_keys_are_allowed():
    assert check_keys({"name": "a", "status": "x"}, ("name",), ("status",)) == []


@pytest.mark.parametrize("value", ["Agent", "a_b", "", "a" * 65, 7])
def test_bad_names_are_rejected(value: object):
    assert check_name(value, "agent")[0].startswith("name: must be")


def test_name_must_equal_stem():
    assert "file stem 'other'" in check_name("agent", "other")[0]

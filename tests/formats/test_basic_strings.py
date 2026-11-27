import pytest

from agents_flow.formats.basic_strings import checked_key, escape_basic, quoted


def test_escape_basic_handles_named_and_control_characters():
    assert escape_basic('a"b\\c\nd') == 'a\\"b\\\\c\\nd'
    assert escape_basic("\x00\x7f\u200b") == "\\u0000\\u007F\\u200B"


def test_escape_basic_keeps_printable_unicode():
    assert escape_basic("é 🙂") == "é 🙂"


def test_escape_basic_rejects_lone_surrogate():
    with pytest.raises(ValueError, match="surrogate"):
        escape_basic("\ud800")


def test_quoted_wraps_in_double_quotes():
    assert quoted("x") == '"x"'


def test_keys_must_be_plain_identifiers():
    assert checked_key("tiers_1-a") == "tiers_1-a"
    with pytest.raises(ValueError, match="plain identifier"):
        checked_key("bad key")

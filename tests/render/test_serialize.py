import tomllib

import pytest

from agents_flow.render.serialize import (
    escape_basic,
    html_comment,
    quoted,
    toml_field,
    toml_multiline_field,
    toml_table,
    yaml_field,
    yaml_frontmatter,
)

TRICKY = 'Say "hi"\\ now:\n\ttab # not a comment \x00 \x7f \u200b é 🙂'


def test_escape_basic_handles_named_and_control_characters():
    assert escape_basic('a"b\\c\nd') == 'a\\"b\\\\c\\nd'
    assert escape_basic("\x00\x7f\u200b") == "\\u0000\\u007F\\u200B"


def test_escape_basic_keeps_printable_unicode():
    assert escape_basic("é 🙂") == "é 🙂"


def test_escape_basic_rejects_lone_surrogate():
    with pytest.raises(ValueError, match="surrogate"):
        escape_basic("\ud800")


def test_toml_strings_round_trip():
    text = "\n".join([toml_field("text", TRICKY), toml_multiline_field("body", TRICKY + '\n"""\n')])
    assert tomllib.loads(text) == {"text": TRICKY, "body": TRICKY + '\n"""\n'}


def test_toml_booleans_and_tables():
    parsed = tomllib.loads("\n".join([toml_table("features"), toml_field("shell_tool", False)]))
    assert parsed == {"features": {"shell_tool": False}}


def test_keys_must_be_plain_identifiers():
    with pytest.raises(ValueError, match="plain identifier"):
        toml_field("bad key", "x")
    with pytest.raises(ValueError, match="plain identifier"):
        yaml_field("a: b", "x")


def test_yaml_field_writes_list_of_mappings():
    lines = yaml_field("rules", [{"action": "edit", "effect": "deny"}])
    assert lines == ["rules:", '  - action: "edit"', '    effect: "deny"']


def test_yaml_frontmatter_starts_with_fence_then_comment():
    text = yaml_frontmatter("Generated.", {"name": "a", "description": 'Say "hi"\nnow'})
    assert text == '---\n# Generated.\nname: "a"\ndescription: "Say \\"hi\\"\\nnow"\n---\n'


def test_yaml_frontmatter_without_comment():
    assert yaml_frontmatter(None, {"name": "a"}) == '---\nname: "a"\n---\n'


def test_html_comment_wraps_one_line_without_double_dash():
    assert html_comment("Generated.") == "<!-- Generated. -->"
    with pytest.raises(ValueError, match="--"):
        html_comment("a -- b")
    with pytest.raises(ValueError, match="one line"):
        html_comment("two\nlines")


def test_comment_must_be_one_line():
    with pytest.raises(ValueError, match="one line"):
        yaml_frontmatter("two\nlines", {})


def test_quoted_wraps_in_double_quotes():
    assert quoted("x") == '"x"'


def test_yaml_field_writes_list_of_strings():
    assert yaml_field("paths", ["db/**", 'a"b']) == ["paths:", '  - "db/**"', '  - "a\\"b"']

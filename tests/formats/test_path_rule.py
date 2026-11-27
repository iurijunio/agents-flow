from pathlib import Path

import pytest

from agents_flow.formats.definition_error import DefinitionError
from agents_flow.formats.path_rule import parse_path_rule


def test_parse_path_rule_needs_no_file():
    rule = parse_path_rule('+++\nname = "tests"\npaths = ["tests/**"]\n+++\nMirror.\n', "tests", Path("x.md"))
    assert (rule.name, rule.paths, rule.body) == ("tests", ("tests/**",), "Mirror.\n")


def test_bom_is_ignored_and_text_kept():
    text = '\ufeff+++\nname = "tests"\npaths = ["tests/**"]\n+++\nMirror.\n'
    assert parse_path_rule(text, "tests", Path("x.md")).text == text


def test_bad_rule_names_its_source():
    with pytest.raises(DefinitionError) as caught:
        parse_path_rule("no fences\n", "tests", Path("x.md"))
    assert caught.value.issues[0].startswith("x.md: file must start")

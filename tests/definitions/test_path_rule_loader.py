from pathlib import Path

import pytest

from agents_flow.definitions.model import DefinitionError
from agents_flow.definitions.path_rule_loader import RULES_FOLDER, load_path_rules, parse_path_rule


def write_rule(kit: Path, stem: str, text: str) -> Path:
    path = kit / RULES_FOLDER / f"{stem}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def test_fixture_rule_loads(fixture_kit: Path):
    (rule,) = load_path_rules(fixture_kit)
    assert (rule.name, rule.paths) == ("migrations", ("db/migrations/**", "**/*.{sql,py}"))
    assert rule.body == "Never edit a released migration. Add a new numbered one.\n"
    assert rule.text == (fixture_kit / RULES_FOLDER / "migrations.md").read_bytes().decode("utf-8")


def test_source_text_keeps_bom_and_line_endings(tmp_path: Path):
    text = '﻿+++\r\nname = "tests"\r\npaths = ["tests/**"]\r\n+++\r\n\r\nMirror.\r\n'
    write_rule(tmp_path, "tests", text)
    (rule,) = load_path_rules(tmp_path)
    assert (rule.text, rule.body) == (text, "Mirror.\n")


def test_every_bad_rule_is_reported(tmp_path: Path):
    broken = write_rule(tmp_path, "broken", "no fences\n")
    wrong = write_rule(tmp_path, "wrong", '+++\nname = "other"\npaths = ["a/**"]\n+++\nx\n')
    with pytest.raises(DefinitionError) as caught:
        load_path_rules(tmp_path)
    assert caught.value.issues[0].startswith(f"{broken}: file must start")
    assert caught.value.issues[1] == f"{wrong}: name: 'other' must equal the file stem 'wrong'"


def test_kit_without_rules_folder_has_no_rules(tmp_path: Path):
    assert load_path_rules(tmp_path) == ()


def test_parse_path_rule_needs_no_file():
    rule = parse_path_rule('+++\nname = "tests"\npaths = ["tests/**"]\n+++\nMirror.\n', "tests", Path("x.md"))
    assert (rule.name, rule.paths, rule.body) == ("tests", ("tests/**",), "Mirror.\n")

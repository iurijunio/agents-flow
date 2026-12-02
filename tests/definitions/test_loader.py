from pathlib import Path

import pytest

from agents_flow.definitions.loader import compose_body, load_definition, load_kit
from agents_flow.definitions.model import Access, Role, Tier
from agents_flow.formats.definition_error import DefinitionError
from tests.conftest import frontmatter_text

VALID = {
    "name": '"probe"',
    "description": '"Probe."',
    "tier": '"strong"',
    "access": '"read-only"',
    "partials": "[]",
}


def test_compose_body_joins_parts_with_one_blank_line():
    assert compose_body("\nBody\n\n", ["First\n", "", "Second"]) == "Body\n\nFirst\n\nSecond\n"


def test_load_kit_reads_fixture_definitions(fixture_kit: Path):
    definitions = {definition.name: definition for definition in load_kit(fixture_kit)}
    assert sorted(definitions) == ["builder", "finder"]
    finder = definitions["finder"]
    assert finder.tier is Tier.FAST
    assert finder.access is Access.READ_ONLY
    assert finder.partials == ("envelope",)
    assert finder.description == 'Find code and return "file:line" only.'
    partial = "Return STATUS, RESULT, EVIDENCE and DECISION_NEEDED.\n"
    assert finder.body == f"You find code. Answer one question.\n\n{partial}"


def test_load_definition_builds_frozen_definition(temp_kit):
    path = temp_kit("probe", frontmatter_text(**VALID))
    definition = load_definition(path, path.parent.parent / "partials")
    assert definition.source == path
    with pytest.raises(AttributeError):
        definition.name = "other"


def test_load_definition_names_file_and_key(temp_kit):
    path = temp_kit("probe", frontmatter_text(**(VALID | {"tier": '"huge"'})))
    with pytest.raises(DefinitionError) as caught:
        load_definition(path, path.parent.parent / "partials")
    assert caught.value.issues == (f"{path}: tier: 'huge' is not one of fast, default, strong",)


def test_load_kit_collects_issues_from_all_files(temp_kit):
    first = temp_kit("first", "no fences here\n")
    second = temp_kit("second", frontmatter_text(**VALID))
    with pytest.raises(DefinitionError) as caught:
        load_kit(first.parent.parent)
    issues = caught.value.issues
    assert issues[0].startswith(f"{first}: file must start")
    assert issues[1] == f"{second}: name: 'probe' must equal the file stem 'second'"


def test_unreadable_partial_becomes_definition_error(temp_kit):
    path = temp_kit("probe", frontmatter_text(**(VALID | {"partials": '["bad"]'})))
    partial = path.parent.parent / "partials" / "bad.md"
    partial.write_bytes(b"\xff\xfe\xfa")
    with pytest.raises(DefinitionError) as caught:
        load_definition(path, partial.parent)
    assert caught.value.issues[0].startswith(f"{partial}: ")


def test_load_kit_requires_agents_folder(tmp_path: Path):
    with pytest.raises(DefinitionError, match="folder not found"):
        load_kit(tmp_path)


def test_load_kit_requires_at_least_one_definition(temp_kit, tmp_path: Path):
    with pytest.raises(DefinitionError, match="no agent definitions"):
        load_kit(tmp_path)


def test_main_agent_fields_are_loaded(temp_kit):
    fields = VALID | {"name": '"orchestrator"', "role": '"main"', "ask_before": '["implementer"]'}
    path = temp_kit("orchestrator", frontmatter_text(**fields))
    definition = load_definition(path, path.parent.parent / "partials")
    assert (definition.role, definition.ask_before) == (Role.MAIN, ("implementer",))


def test_subagent_is_the_default_role(temp_kit):
    path = temp_kit("probe", frontmatter_text(**VALID))
    definition = load_definition(path, path.parent.parent / "partials")
    assert (definition.role, definition.ask_before) == (Role.SUBAGENT, ())

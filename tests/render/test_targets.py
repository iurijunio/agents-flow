from pathlib import Path

import pytest

from agents_flow.definitions.model import SkillDefinition
from agents_flow.formats.path_rule import PathRule
from agents_flow.render.targets import RENDERERS, render_all, render_rules, render_skills


def test_registry_names_the_three_tools():
    assert list(RENDERERS) == ["claude", "codex", "opencode"]


def test_render_all_renders_each_definition_for_each_tool(make_definition):
    definitions = [make_definition(name="one"), make_definition(name="two")]
    paths = [str(file.path) for file in render_all(definitions, ["claude", "codex"])]
    assert paths == [
        ".claude/agents/one.md",
        ".codex/agents/one.toml",
        ".claude/agents/two.md",
        ".codex/agents/two.toml",
    ]


def test_render_all_rejects_unknown_tool(make_definition):
    with pytest.raises(KeyError):
        render_all([make_definition()], ["cursor"])


def make_skill() -> SkillDefinition:
    return SkillDefinition("prd", "Write the PRD.", (), "Body.\n", (), Path("kit/skills/prd/SKILL.md"))


@pytest.mark.parametrize(
    ("tools", "paths"),
    [
        (["claude"], [".claude/skills/prd/SKILL.md"]),
        (["codex", "opencode"], [".agents/skills/prd/SKILL.md"]),
        (["claude", "opencode"], [".claude/skills/prd/SKILL.md", ".agents/skills/prd/SKILL.md"]),
    ],
)
def test_render_skills_writes_each_skill_folder_once(tools: list[str], paths: list[str]):
    assert [str(file.path) for file in render_skills([make_skill()], tools)] == paths


def test_render_skills_rejects_unknown_tool():
    with pytest.raises(KeyError):
        render_skills([make_skill()], ["cursor"])


RULE = PathRule("tests", ("tests/**",), "Mirror the code.\n", "source", Path("kit/rules/tests.md"))


@pytest.mark.parametrize(
    ("tools", "paths"),
    [
        (["claude"], [".claude/rules/tests.md"]),
        (["codex", "opencode"], [".agents-flow/rules/tests.md"]),
        (["opencode", "claude"], [".agents-flow/rules/tests.md", ".claude/rules/tests.md"]),
    ],
)
def test_render_rules_writes_each_rule_once_per_folder(tools: list[str], paths: list[str]):
    assert [str(file.path) for file in render_rules([RULE], tools)] == paths


def test_render_rules_rejects_unknown_tool():
    with pytest.raises(KeyError):
        render_rules([RULE], ["cursor"])

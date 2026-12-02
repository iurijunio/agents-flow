from pathlib import Path

import pytest

from agents_flow.config.paths import config_path
from agents_flow.config.store import read_config
from agents_flow.definitions.model import Role, SkillDefinition, Tier
from agents_flow.formats.path_rule import PathRule
from agents_flow.render.targets import RENDERERS, parse_tools, render_all, render_rules, render_skills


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


def test_main_agent_is_rendered_only_for_opencode(make_definition):
    main = make_definition(name="orchestrator", role=Role.MAIN)
    paths = [str(file.path) for file in render_all([main], ["claude", "codex", "opencode"])]
    assert paths == [".opencode/agents/orchestrator.md"]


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


def test_render_all_uses_the_project_tiers(tmp_path: Path, make_definition):
    config_path(tmp_path).parent.mkdir()
    config_path(tmp_path).write_text('[tiers.claude]\ndefault = "opus"\n', encoding="utf-8")
    definitions = [
        make_definition(name="one", tier=Tier.DEFAULT),
        make_definition(name="two", tier=Tier.FAST),
    ]
    one, two = render_all(definitions, ["claude"], read_config(tmp_path).tiers)
    assert 'model: "opus"\n' in one.content
    assert "model:" not in two.content


def test_render_all_without_tiers_uses_the_defaults(make_definition):
    (file,) = render_all([make_definition(tier=Tier.STRONG)], ["claude"])
    assert 'model: "opus"\n' in file.content


def test_parse_tools_keeps_order_without_repeats() -> None:
    assert parse_tools("codex, claude,codex") == ("codex", "claude")


@pytest.mark.parametrize("text", ["", "vim", "claude,vim"])
def test_parse_tools_rejects_unknown(text: str) -> None:
    with pytest.raises(ValueError, match="choose from"):
        parse_tools(text)

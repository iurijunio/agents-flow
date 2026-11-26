import pytest

from agents_flow.render.targets import RENDERERS, render_all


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

"""Tool labels of project paths."""

from agents_flow.install.commands.tool_paths import tool_label


def test_tool_label() -> None:
    assert tool_label(".claude/agents/a.md") == "claude"
    assert tool_label(".codex/hooks.json") == "codex"
    assert tool_label("opencode.jsonc") == "opencode"
    assert tool_label(".agents/skills/x/SKILL.md") == "codex+opencode"
    assert tool_label("AGENTS.md") == "kit"

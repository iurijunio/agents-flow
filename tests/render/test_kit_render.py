"""Render a whole kit with the project tiers."""

from pathlib import Path

import pytest

from agents_flow.formats.definition_error import DefinitionError
from agents_flow.render.kit_render import render_kit
from tests.conftest import FIXTURE_KIT

ALL_OPUS = {"claude": {"fast": "opus", "default": "opus", "strong": "opus"}}


def test_tiers_reach_the_agents() -> None:
    files = render_kit(FIXTURE_KIT, ("claude",), ALL_OPUS)
    agents = [file for file in files if str(file.path).startswith(".claude/agents/")]
    assert agents
    assert all('model: "opus"' in file.content for file in agents)


def test_skills_and_rules_rendered() -> None:
    paths = {str(file.path) for file in render_kit(FIXTURE_KIT, ("codex",))}
    assert any(path.startswith(".agents/skills/") for path in paths)
    assert any(path.startswith(".agents-flow/rules/") for path in paths)


def test_bad_kit_raises(tmp_path: Path) -> None:
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "bad.md").write_text("no frontmatter\n", encoding="utf-8")
    with pytest.raises(DefinitionError):
        render_kit(tmp_path, ("claude",))

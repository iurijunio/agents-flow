"""Registry of target tools, their agent renderers and their skill folders."""

from collections.abc import Callable, Iterable
from pathlib import PurePosixPath

from agents_flow.definitions.model import AgentDefinition, SkillDefinition
from agents_flow.render import claude_code, codex, opencode, skills
from agents_flow.render.rendered import RenderedFile

Renderer = Callable[[AgentDefinition], RenderedFile]
RENDERERS: dict[str, Renderer] = {
    "claude": claude_code.render,
    "codex": codex.render,
    "opencode": opencode.render,
}
CLAUDE_SKILLS = PurePosixPath(".claude/skills")
SHARED_SKILLS = PurePosixPath(".agents/skills")
SKILL_FOLDERS: dict[str, PurePosixPath] = {
    "claude": CLAUDE_SKILLS,
    "codex": SHARED_SKILLS,
    "opencode": SHARED_SKILLS,
}


def render_all(definitions: Iterable[AgentDefinition], tools: Iterable[str]) -> list[RenderedFile]:
    """Render every definition for every tool. Raise KeyError for an unknown tool."""
    renderers = [RENDERERS[tool] for tool in tools]
    return [renderer(definition) for definition in definitions for renderer in renderers]


def render_skills(definitions: Iterable[SkillDefinition], tools: Iterable[str]) -> list[RenderedFile]:
    """Render every skill once per distinct skill folder. Raise KeyError for an unknown tool."""
    folders = list(dict.fromkeys(SKILL_FOLDERS[tool] for tool in tools))
    return [file for skill in definitions for folder in folders for file in skills.render(skill, folder)]

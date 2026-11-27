"""Registry of target tools: their agent renderers, skill layouts and path rule renderers.

Each renderer owns its output folder. Skills and hook-read rules shared by Codex and OpenCode are
written once when either tool is selected.
"""

from collections.abc import Callable, Iterable

from agents_flow.definitions.model import AgentDefinition, SkillDefinition
from agents_flow.formats.path_rule import PathRule
from agents_flow.render import claude_code, codex, opencode, path_rules, skills
from agents_flow.render.rendered import RenderedFile

Renderer = Callable[[AgentDefinition], RenderedFile]
RuleRenderer = Callable[[PathRule], RenderedFile]
RENDERERS: dict[str, Renderer] = {
    "claude": claude_code.render,
    "codex": codex.render,
    "opencode": opencode.render,
}
SKILL_LAYOUTS: dict[str, skills.SkillLayout] = {
    "claude": skills.CLAUDE_LAYOUT,
    "codex": skills.SHARED_LAYOUT,
    "opencode": skills.SHARED_LAYOUT,
}
RULE_RENDERERS: dict[str, RuleRenderer] = {
    "claude": path_rules.claude_rule,
    "codex": path_rules.hook_rule,
    "opencode": path_rules.hook_rule,
}


def render_all(definitions: Iterable[AgentDefinition], tools: Iterable[str]) -> list[RenderedFile]:
    """Render every definition for every tool. Raise KeyError for an unknown tool."""
    renderers = [RENDERERS[tool] for tool in tools]
    return [renderer(definition) for definition in definitions for renderer in renderers]


def render_skills(definitions: Iterable[SkillDefinition], tools: Iterable[str]) -> list[RenderedFile]:
    """Render every skill once per distinct skill layout. Raise KeyError for an unknown tool."""
    layouts = list(dict.fromkeys(SKILL_LAYOUTS[tool] for tool in tools))
    return [file for skill in definitions for layout in layouts for file in skills.render(skill, layout)]


def render_rules(rules: Iterable[PathRule], tools: Iterable[str]) -> list[RenderedFile]:
    """Render every path rule once per distinct rule renderer. Raise KeyError for an unknown tool."""
    renderers = list(dict.fromkeys(RULE_RENDERERS[tool] for tool in tools))
    return [renderer(rule) for rule in rules for renderer in renderers]

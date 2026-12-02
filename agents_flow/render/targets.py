"""Registry of target tools: their agent renderers, skill layouts and path rule renderers.

Each renderer owns its output folder. Agent models come from the tier tables of the project config
(`Config.tiers`); the defaults apply when none are given. Skills and hook-read rules shared by Codex
and OpenCode are written once when either tool is selected.
"""

from collections.abc import Callable, Iterable, Mapping
from pathlib import PurePosixPath

from agents_flow.config.model import default_tiers
from agents_flow.definitions.model import AgentDefinition, Role, SkillDefinition
from agents_flow.formats.path_rule import PathRule
from agents_flow.render import claude_code, codex, opencode, path_rules, skills
from agents_flow.render.rendered import RenderedFile

Renderer = Callable[[AgentDefinition, Mapping[str, str]], RenderedFile]
Tiers = Mapping[str, Mapping[str, str]]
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
AGENT_FOLDERS: dict[str, PurePosixPath] = {
    "claude": claude_code.OUTPUT_FOLDER,
    "codex": codex.OUTPUT_FOLDER,
    "opencode": opencode.OUTPUT_FOLDER,
}
MAIN_AGENT_TOOLS = frozenset({"opencode"})
"""Tools with a main agent file. In the others the session is the main agent, guided by AGENTS.md."""
RULE_RENDERERS: dict[str, RuleRenderer] = {
    "claude": path_rules.claude_rule,
    "codex": path_rules.hook_rule,
    "opencode": path_rules.hook_rule,
}


def tool_folder(tool: str) -> PurePosixPath:
    """The project folder a tool reads its own files from (`.claude`, `.codex`, `.opencode`)."""
    return AGENT_FOLDERS[tool].parent


def parse_tools(text: str) -> tuple[str, ...]:
    """Split a comma list of tool names, without repeats. Raise ValueError for none or an unknown name."""
    tools = tuple(dict.fromkeys(name.strip() for name in text.split(",") if name.strip()))
    unknown = [name for name in tools if name not in RENDERERS]
    if unknown or not tools:
        raise ValueError(f"choose from {', '.join(RENDERERS)}; got '{text}'")
    return tools


def skill_folders(tools: Iterable[str]) -> tuple[PurePosixPath, ...]:
    """The distinct skills folders of the tools, in tool order. Raise KeyError for an unknown tool."""
    return tuple(dict.fromkeys(SKILL_LAYOUTS[tool].folder for tool in tools))


def render_all(
    definitions: Iterable[AgentDefinition], tools: Iterable[str], tiers: Tiers | None = None
) -> list[RenderedFile]:
    """Render every definition for every tool with that tool's tier table (tool -> tier -> model).

    A main agent is rendered only for the tools in MAIN_AGENT_TOOLS.

    Raise KeyError for an unknown tool. No `tiers` means the default tables.
    """
    tables = default_tiers() if tiers is None else tiers
    picked = [(tool, RENDERERS[tool], tables.get(tool, {})) for tool in tools]
    return [
        render(definition, models)
        for definition in definitions
        for tool, render, models in picked
        if definition.role is Role.SUBAGENT or tool in MAIN_AGENT_TOOLS
    ]


def render_skills(definitions: Iterable[SkillDefinition], tools: Iterable[str]) -> list[RenderedFile]:
    """Render every skill once per distinct skill layout. Raise KeyError for an unknown tool."""
    layouts = list(dict.fromkeys(SKILL_LAYOUTS[tool] for tool in tools))
    return [file for skill in definitions for layout in layouts for file in skills.render(skill, layout)]


def render_rules(rules: Iterable[PathRule], tools: Iterable[str]) -> list[RenderedFile]:
    """Render every path rule once per distinct rule renderer. Raise KeyError for an unknown tool."""
    renderers = list(dict.fromkeys(RULE_RENDERERS[tool] for tool in tools))
    return [renderer(rule) for rule in rules for renderer in renderers]

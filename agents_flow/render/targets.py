"""Registry of target tools and their renderers."""

from collections.abc import Callable, Iterable

from agents_flow.definitions.model import AgentDefinition
from agents_flow.render import claude_code, codex, opencode
from agents_flow.render.rendered import RenderedFile

Renderer = Callable[[AgentDefinition], RenderedFile]
RENDERERS: dict[str, Renderer] = {
    "claude": claude_code.render,
    "codex": codex.render,
    "opencode": opencode.render,
}


def render_all(definitions: Iterable[AgentDefinition], tools: Iterable[str]) -> list[RenderedFile]:
    """Render every definition for every tool. Raise KeyError for an unknown tool."""
    renderers = [RENDERERS[tool] for tool in tools]
    return [renderer(definition) for definition in definitions for renderer in renderers]

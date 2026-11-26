"""Render a definition as a Claude Code subagent: `.claude/agents/<name>.md`."""

from pathlib import PurePosixPath

from agents_flow.definitions.model import Access, AgentDefinition, Tier
from agents_flow.render.rendered import RenderedFile, generated_notice
from agents_flow.render.serialize import markdown_document, yaml_frontmatter

OUTPUT_FOLDER = PurePosixPath(".claude/agents")
MODELS = {Tier.FAST: "haiku", Tier.DEFAULT: "sonnet", Tier.STRONG: "opus"}
READ_TOOLS = ("Read", "Grep", "Glob")
SHELL_TOOLS = ("Bash", "PowerShell")
EDIT_TOOLS = ("Edit", "Write")
TOOLS = {
    Access.READ_ONLY: READ_TOOLS,
    Access.SHELL: READ_TOOLS + SHELL_TOOLS,
    Access.EDIT: READ_TOOLS + SHELL_TOOLS + EDIT_TOOLS,
}


def render(definition: AgentDefinition) -> RenderedFile:
    """Build the Markdown file with YAML frontmatter."""
    fields = {
        "name": definition.name,
        "description": definition.description,
        "tools": ", ".join(TOOLS[definition.access]),
        "model": MODELS[definition.tier],
    }
    frontmatter = yaml_frontmatter(generated_notice(definition), fields)
    return RenderedFile(
        path=OUTPUT_FOLDER / f"{definition.name}.md",
        content=markdown_document(frontmatter, definition.body),
    )

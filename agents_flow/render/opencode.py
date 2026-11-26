"""Render a definition as an OpenCode subagent: `.opencode/agents/<name>.md`.

The agent ID comes from the file name. The model is inherited from the parent session.
OpenCode sets reasoning effort as a model variant, so no effort is written without a model.
"""

from pathlib import PurePosixPath

from agents_flow.definitions.model import Access, AgentDefinition
from agents_flow.render.rendered import RenderedFile, generated_notice
from agents_flow.render.serialize import markdown_document, yaml_frontmatter

OUTPUT_FOLDER = PurePosixPath(".opencode/agents")
EFFECTS = {
    Access.READ_ONLY: {"edit": "deny", "shell": "deny"},
    Access.SHELL: {"edit": "deny", "shell": "allow"},
    Access.EDIT: {"edit": "allow", "shell": "allow"},
}


def permissions(access: Access) -> list[dict[str, str]]:
    """One rule per action, covering every resource."""
    return [
        {"action": action, "resource": "*", "effect": effect} for action, effect in EFFECTS[access].items()
    ]


def render(definition: AgentDefinition) -> RenderedFile:
    """Build the Markdown file with YAML frontmatter."""
    fields = {
        "description": definition.description,
        "mode": "subagent",
        "permissions": permissions(definition.access),
    }
    frontmatter = yaml_frontmatter(generated_notice(definition), fields)
    return RenderedFile(
        path=OUTPUT_FOLDER / f"{definition.name}.md",
        content=markdown_document(frontmatter, definition.body),
    )

"""Render a definition as an OpenCode subagent: `.opencode/agents/<name>.md`.

The agent ID comes from the file name. The model comes from the tier table of the project config
(`provider/model`, a variant included); a tier with no model inherits the parent session's model.
OpenCode sets reasoning effort as a model variant, so no effort is written without a model.
"""

from collections.abc import Mapping
from pathlib import PurePosixPath

from agents_flow.definitions.model import Access, AgentDefinition
from agents_flow.render.rendered import RenderedFile, generated_notice
from agents_flow.render.serialize import YamlValue, markdown_document, yaml_frontmatter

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


def render(definition: AgentDefinition, models: Mapping[str, str]) -> RenderedFile:
    """Build the Markdown file with YAML frontmatter. `models` maps tier name to model id."""
    fields: dict[str, YamlValue] = {"description": definition.description, "mode": "subagent"}
    if model := models.get(definition.tier.value):
        fields["model"] = model
    fields["permissions"] = permissions(definition.access)
    frontmatter = yaml_frontmatter(generated_notice(definition), fields)
    return RenderedFile(
        path=OUTPUT_FOLDER / f"{definition.name}.md",
        content=markdown_document(frontmatter, definition.body),
    )

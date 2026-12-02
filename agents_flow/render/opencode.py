"""Render a definition as an OpenCode subagent: `.opencode/agents/<name>.md`.

The agent ID comes from the file name. The model comes from the tier table of the project config
(`provider/model`, a variant included); a tier with no model inherits the parent session's model.
OpenCode sets reasoning effort as a model variant, so no effort is written without a model.
Agent rules only deny. OpenCode adds an agent's rules after the project's and applies the last
match, so an agent `allow` on `*` would undo every project `ask` and `deny` (delete, push,
migration). What the agent may do is the default, and the project rules still apply to it.
"""

from collections.abc import Mapping
from pathlib import PurePosixPath

from agents_flow.definitions.model import Access, AgentDefinition
from agents_flow.render.rendered import RenderedFile, generated_notice
from agents_flow.render.serialize import YamlValue, markdown_document, yaml_frontmatter

OUTPUT_FOLDER = PurePosixPath(".opencode/agents")
DENIED = {
    Access.READ_ONLY: ("edit", "shell"),
    Access.SHELL: ("edit",),
    Access.EDIT: (),
}


def permissions(access: Access) -> list[dict[str, str]]:
    """One `deny` rule per action the access does not grant, covering every resource."""
    return [{"action": action, "resource": "*", "effect": "deny"} for action in DENIED[access]]


def render(definition: AgentDefinition, models: Mapping[str, str]) -> RenderedFile:
    """Build the Markdown file with YAML frontmatter. `models` maps tier name to model id."""
    fields: dict[str, YamlValue] = {"description": definition.description, "mode": "subagent"}
    if model := models.get(definition.tier.value):
        fields["model"] = model
    if rules := permissions(definition.access):
        fields["permissions"] = rules
    frontmatter = yaml_frontmatter(generated_notice(definition), fields)
    return RenderedFile(
        path=OUTPUT_FOLDER / f"{definition.name}.md",
        content=markdown_document(frontmatter, definition.body),
    )

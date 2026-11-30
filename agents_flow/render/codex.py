"""Render a definition as a Codex custom agent: `.codex/agents/<name>.toml`.

The reasoning effort follows the tier. The model comes from the tier table of the project config;
a tier with no model inherits the parent session's model.
"""

from collections.abc import Mapping
from pathlib import PurePosixPath

from agents_flow.definitions.model import Access, AgentDefinition, Tier
from agents_flow.render.rendered import RenderedFile, generated_notice
from agents_flow.render.serialize import toml_comment, toml_field, toml_multiline_field, toml_table

OUTPUT_FOLDER = PurePosixPath(".codex/agents")
REASONING_EFFORT = {Tier.FAST: "low", Tier.DEFAULT: "medium", Tier.STRONG: "high"}


def features(access: Access) -> list[str]:
    """Read-only agents lose the shell tool; other levels keep the defaults."""
    if access is not Access.READ_ONLY:
        return []
    return ["", toml_table("features"), toml_field("shell_tool", False)]


def model_lines(definition: AgentDefinition, models: Mapping[str, str]) -> list[str]:
    """The `model` field when the tier has a model, else nothing."""
    model = models.get(definition.tier.value)
    return [toml_field("model", model)] if model else []


def render(definition: AgentDefinition, models: Mapping[str, str]) -> RenderedFile:
    """Build the TOML file. `models` maps tier name to model id."""
    lines = [
        toml_comment(generated_notice(definition)),
        toml_field("name", definition.name),
        toml_field("description", definition.description),
        *model_lines(definition, models),
        toml_field("model_reasoning_effort", REASONING_EFFORT[definition.tier]),
        toml_multiline_field("developer_instructions", definition.body),
        *features(definition.access),
    ]
    return RenderedFile(
        path=OUTPUT_FOLDER / f"{definition.name}.toml",
        content="\n".join(lines) + "\n",
    )

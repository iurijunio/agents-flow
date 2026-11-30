"""Which tool a project path belongs to, from the folders the renderers and tool configs own."""

from pathlib import Path

from agents_flow.install.tool_config import opencode
from agents_flow.render.targets import RENDERERS, SKILL_LAYOUTS, tool_folder

KIT_LABEL = "kit"
DETECT_FILES = {"opencode": (str(opencode.CONFIG), str(opencode.CONFIG_JSONC))}


def tool_marks(tool: str) -> tuple[str, ...]:
    """Project paths whose presence shows that the project uses the tool."""
    return (str(tool_folder(tool)), *DETECT_FILES.get(tool, ()))


def uses_tool(target: Path, tool: str) -> bool:
    """True when the project has the tool's folder or config file."""
    return any((target / mark).exists() for mark in tool_marks(tool))


def tool_label(path: str) -> str:
    """The tool (or tools, joined by `+`) a project-relative path belongs to, else `kit`."""
    for folder in dict.fromkeys(layout.folder for layout in SKILL_LAYOUTS.values()):
        if path.startswith(f"{folder}/"):
            return "+".join(tool for tool, layout in SKILL_LAYOUTS.items() if layout.folder == folder)
    for tool in RENDERERS:
        if path.startswith(f"{tool_folder(tool)}/") or path in DETECT_FILES.get(tool, ()):
            return tool
    return KIT_LABEL

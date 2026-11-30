"""Find the tools a project uses and check the Python that runs the installer."""

import shutil
import sys
from collections.abc import Callable
from pathlib import Path

from agents_flow.install.commands import texts
from agents_flow.install.commands.tool_paths import uses_tool
from agents_flow.render.targets import RENDERERS

MIN_PYTHON = (3, 11)
Which = Callable[[str], str | None]


def detect_tools(target: Path, which: Which = shutil.which) -> tuple[str, ...]:
    """Tools with a project folder or file, or an executable of the same name on PATH."""
    return tuple(tool for tool in RENDERERS if uses_tool(target, tool) or which(tool))


def python_problem(version: tuple[int, ...] = tuple(sys.version_info[:2])) -> str | None:
    """A message when this Python is older than the installer needs, else None."""
    if version >= MIN_PYTHON:
        return None
    needed, current = ".".join(map(str, MIN_PYTHON)), ".".join(map(str, version))
    return texts.PYTHON_TOO_OLD.format(needed=needed, current=current)

"""Project instructions for a dev install: the kit `AGENTS.md` and a `CLAUDE.md` pointer to it.

Both are written only into a target that has neither file. Merging into existing files with
markers belongs to the final installer.
"""

from pathlib import Path, PurePosixPath

from agents_flow.install.writer import resolve_inside
from agents_flow.render.rendered import RenderedFile

AGENTS_FILE = PurePosixPath("AGENTS.md")
CLAUDE_FILE = PurePosixPath("CLAUDE.md")
CLAUDE_POINTER = f"@{AGENTS_FILE}\n"


class InstructionsError(ValueError):
    """The kit `AGENTS.md` cannot be read."""


def existing_instructions(target: Path) -> list[str]:
    """Names of the instruction files the target already has."""
    names = (AGENTS_FILE, CLAUDE_FILE)
    return [str(name) for name in names if resolve_inside(target, name).exists()]


def skip_notice(target: Path) -> str | None:
    """One line saying the instruction files were left alone, or None when they get written."""
    existing = existing_instructions(target)
    if not existing:
        return None
    return f"Skipped {AGENTS_FILE} and {CLAUDE_FILE}: the target already has {', '.join(existing)}"


def read_kit_agents(kit: Path) -> str:
    """The kit `AGENTS.md`, unchanged. Raise InstructionsError naming the file."""
    path = kit / AGENTS_FILE
    try:
        return path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise InstructionsError(f"{path}: {error}") from error


def instruction_files(kit: Path, target: Path) -> list[RenderedFile]:
    """`AGENTS.md` and `CLAUDE.md` when the target has neither; otherwise nothing."""
    if existing_instructions(target):
        return []
    return [RenderedFile(AGENTS_FILE, read_kit_agents(kit)), RenderedFile(CLAUDE_FILE, CLAUDE_POINTER)]

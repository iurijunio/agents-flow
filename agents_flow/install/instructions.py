"""Project instructions: the kit `AGENTS.md` block and the `CLAUDE.md` pointer to it.

The installer merges both (`instruction_merges`): the kit block at the top of `AGENTS.md`, the
pointer as the first line of `CLAUDE.md`. A project with only a `CLAUDE.md` with content gets an
offer (`claude_move_offer`) to move that content into `AGENTS.md` below the block, because
OpenCode ignores `CLAUDE.md` when `AGENTS.md` exists. The dev install keeps its older rule: both
files are written only into a target that has neither (`instruction_files`).
"""

from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from agents_flow.install.merge.agents_md import AGENTS_FILE as AGENTS_NAME
from agents_flow.install.merge.agents_md import merge_agents
from agents_flow.install.merge.claude_md import CLAUDE_FILE as CLAUDE_NAME
from agents_flow.install.merge.claude_md import POINTER, merge_claude, move_offer, remove_claude
from agents_flow.install.merge.prior import FIRST_INSTALL, PriorState
from agents_flow.install.merge.result import MergeResult
from agents_flow.install.writer import read_project_text, resolve_inside
from agents_flow.render.rendered import RenderedFile

AGENTS_FILE = PurePosixPath(AGENTS_NAME)
CLAUDE_FILE = PurePosixPath(CLAUDE_NAME)
CLAUDE_POINTER = f"{POINTER}\n"


class InstructionsError(ValueError):
    """The kit `AGENTS.md` cannot be read."""


@dataclass(frozen=True)
class InstructionsMerge:
    """One instructions merge. Empty `kit_text` removes the block and the pointer (uninstall).

    `move` is the user's answer to the move offer; the priors come from the manifest.
    """

    target: Path
    kit_text: str
    agents_prior: PriorState = FIRST_INSTALL
    claude_prior: PriorState = FIRST_INSTALL
    move: bool = False


def claude_move_offer(target: Path) -> str:
    """The `CLAUDE.md` content the plan offers to move into `AGENTS.md` ("" when no offer)."""
    return move_offer(read_project_text(target, AGENTS_FILE), read_project_text(target, CLAUDE_FILE))


def instruction_merges(request: InstructionsMerge) -> tuple[MergeResult, MergeResult]:
    """The `AGENTS.md` and `CLAUDE.md` merges. Raise MergeError on broken markers."""
    agents = read_project_text(request.target, AGENTS_FILE)
    claude = read_project_text(request.target, CLAUDE_FILE)
    if not request.kit_text:
        return merge_agents(agents, "", request.agents_prior), remove_claude(claude, request.claude_prior)
    moved = move_offer(agents, claude) if request.move else ""
    return (
        merge_agents(agents, request.kit_text, request.agents_prior, moved),
        merge_claude(claude, request.claude_prior, moved=bool(moved)),
    )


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
    """The kit `AGENTS.md` with LF line endings (a Windows checkout may hold CRLF).

    Raise InstructionsError naming the file.
    """
    path = kit / AGENTS_FILE
    try:
        return path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError) as error:
        raise InstructionsError(f"{path}: {error}") from error


def instruction_files(kit: Path, target: Path) -> list[RenderedFile]:
    """Dev install: `AGENTS.md` and `CLAUDE.md` when the target has neither; otherwise nothing."""
    if existing_instructions(target):
        return []
    return [RenderedFile(AGENTS_FILE, read_kit_agents(kit)), RenderedFile(CLAUDE_FILE, CLAUDE_POINTER)]

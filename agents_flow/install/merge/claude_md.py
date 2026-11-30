"""`CLAUDE.md`: a first line `@AGENTS.md` that points Claude Code to `AGENTS.md`.

The kit owns that line when it wrote it (entry `/0`); a line the project had stays on removal.
A project with only a `CLAUDE.md` with content gets an offer to move the content to `AGENTS.md`.
"""

from agents_flow.install.merge.prior import FIRST_INSTALL, PriorState
from agents_flow.install.merge.result import KIND_MARKERS, MergeError, MergeResult, OwnedEntry
from agents_flow.install.merge.text_style import NEW_FILE, apply_style, split_style

CLAUDE_FILE = "CLAUDE.md"
POINTER = "@AGENTS.md"
POINTER_ENTRY = OwnedEntry("/0", POINTER)


def lines_of(text: str | None) -> list[str]:
    """The LF lines of a text, [] when absent or empty."""
    body = split_style(text)[0] if text is not None else ""
    return body.split("\n") if body else []


def has_pointer(text: str | None) -> bool:
    """True when the first line is the pointer."""
    lines = lines_of(text)
    return bool(lines) and lines[0].strip() == POINTER


def move_offer(agents_before: str | None, claude_before: str | None) -> str:
    """The `CLAUDE.md` content to offer to move into `AGENTS.md` ("" when there is no offer)."""
    if agents_before is not None:
        return ""
    lines = lines_of(claude_before)
    content = "\n".join(lines[1:] if has_pointer(claude_before) else lines).strip("\n")
    return content + "\n" if content.strip() else ""


def claude_result(
    before: str | None, body: str | None, entries: tuple[OwnedEntry, ...], created: bool
) -> MergeResult:
    """The MergeResult for a new LF body (None deletes the file), in the file's own style."""
    if body is not None and entries and not has_pointer(body):
        raise MergeError(f"{CLAUDE_FILE}: the merged pointer does not parse back")
    if body is None:
        after = None
    elif before is not None and body == split_style(before)[0]:
        after = before
    else:
        after = apply_style(body, split_style(before)[1] if before is not None else NEW_FILE)
    return MergeResult(CLAUDE_FILE, KIND_MARKERS, before, after, entries, (), created=created)


def merge_claude(before: str | None, prior: PriorState = FIRST_INSTALL, moved: bool = False) -> MergeResult:
    """Add the pointer: a new file, the first line, or the whole file after a move."""
    created = before is None or prior.created
    if before is None or moved:
        return claude_result(before, POINTER + "\n", (POINTER_ENTRY,), created)
    if has_pointer(before):
        owned = (POINTER_ENTRY,) if POINTER_ENTRY in prior.entries else ()
        return claude_result(before, split_style(before)[0], owned, created)
    return claude_result(before, POINTER + "\n" + split_style(before)[0], (POINTER_ENTRY,), created)


def remove_claude(before: str | None, prior: PriorState) -> MergeResult:
    """Remove the pointer the kit wrote; a file left with only the pointer keeps it unless the kit made it."""
    if before is None or POINTER_ENTRY not in prior.entries or not has_pointer(before):
        return claude_result(before, None if before is None else split_style(before)[0], (), prior.created)
    rest = "\n".join(lines_of(before)[1:])
    if rest.strip():
        return claude_result(before, rest, (), prior.created)
    return claude_result(before, None if prior.created else split_style(before)[0], (), prior.created)

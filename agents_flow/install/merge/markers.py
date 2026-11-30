"""A kit block between two marker lines inside a project text file.

The block is found by its markers, so it needs no manifest entry: a new block replaces the old
one in place, and a removal drops it with the blank lines that joined it to the project text.
All functions work on LF text (see `text_style.py`).
"""

from dataclasses import dataclass

from agents_flow.install.merge.result import MergeError


@dataclass(frozen=True)
class Markers:
    """The begin and end lines of a kit block in one file."""

    path: str
    begin: str
    end: str

    def wrap(self, content: str) -> str:
        """The block: begin line, content, end line."""
        return f"{self.begin}\n{content.strip(chr(10))}\n{self.end}"


def block_span(markers: Markers, lines: list[str]) -> tuple[int, int] | None:
    """Line indexes of the begin and end markers, or None. Raise MergeError on broken markers."""
    begins = [i for i, line in enumerate(lines) if line.strip() == markers.begin]
    ends = [i for i, line in enumerate(lines) if line.strip() == markers.end]
    if not begins and not ends:
        return None
    if len(begins) != 1 or len(ends) != 1 or ends[0] < begins[0]:
        raise MergeError(f"{markers.path}: expected one '{markers.begin}' line before one '{markers.end}'")
    return begins[0], ends[0]


def split_block(markers: Markers, body: str) -> tuple[str, str]:
    """The project text before and after the kit block (the whole text is before when none)."""
    lines = body.split("\n")
    span = block_span(markers, lines)
    if span is None:
        return body, ""
    return "\n".join(lines[: span[0]]), "\n".join(lines[span[1] + 1 :])


def joined(parts: list[str]) -> str:
    """Non-empty parts joined by one blank line, with a final new line ("" when all are empty)."""
    kept = [part.strip("\n") for part in parts if part.strip("\n")]
    return "\n\n".join(kept) + "\n" if kept else ""


def with_block(markers: Markers, body: str, content: str, at_top: bool) -> str:
    """The text with the kit block: replaced where it is, else at the top or the end."""
    block = markers.wrap(content)
    if block_span(markers, body.split("\n")) is not None:
        before, after = split_block(markers, body)
        return joined([before, block, after])
    return joined([block, body] if at_top else [body, block])


def without_block(markers: Markers, body: str) -> str:
    """The project text with the kit block removed."""
    before, after = split_block(markers, body)
    return joined([before, after])


def check_block(markers: Markers, body: str, content: str) -> None:
    """Parse the merged text back: exactly one block holding `content`. Raise MergeError if not."""
    span = block_span(markers, body.split("\n"))
    lines = body.split("\n")
    if span is None or "\n".join(lines[span[0] : span[1] + 1]) != markers.wrap(content):
        raise MergeError(f"{markers.path}: the merged kit block does not parse back")

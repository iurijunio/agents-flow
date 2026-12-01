"""The text a write or edit would leave on disk, so the gate can check it before the tool runs.

A `patch` call is not covered: its diff would need a full apply, and the post-tool check already
runs on the file it changes.
"""

from pathlib import Path

from agents_flow.hooks.events import ToolCall


def read_text(full: Path) -> str | None:
    """File text, or None when the file is missing or unreadable."""
    try:
        return full.read_text(encoding="utf-8", errors="replace")
    except OSError:  # swallow: a missing or unreadable file means the text is unknown
        return None


def proposed_text(full: Path, call: ToolCall) -> str | None:
    """Text after the call, or None when it cannot be known.

    None for a patch, a write without content, an edit without `old_text`, and an edit whose
    `old_text` is missing or not unique in the current file.
    """
    if call.content:
        return call.content
    if not call.old_text:
        return None
    current = read_text(full)
    if current is None or current.count(call.old_text) != 1:
        return None
    return current.replace(call.old_text, call.new_text, 1)

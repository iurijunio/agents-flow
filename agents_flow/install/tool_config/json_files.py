"""Kit entries shared by the JSON tool configs: hook groups and list items.

The merge itself (ownership, conflicts, format) lives in `agents_flow/install/merge/`.
"""

from agents_flow.install.merge.pointer import pointer_of
from agents_flow.install.merge.result import OwnedEntry


def command_group(command: str, windows: str = "") -> dict:
    """One hook group that runs `command` for every match of the event.

    `windows` is a Windows-only override (`commandWindows`, Codex); empty means none.
    """
    hook = {"type": "command", "command": command}
    if windows:
        hook["commandWindows"] = windows
    return {"hooks": [hook]}


def hook_entries(events: tuple[str, ...], group: dict) -> tuple[OwnedEntry, ...]:
    """The kit hook group as one owned item of `hooks.<event>` for each event."""
    return tuple(OwnedEntry(pointer_of(["hooks", event]), group, in_array=True) for event in events)


def list_entries(tokens: list[str], items: list) -> tuple[OwnedEntry, ...]:
    """Each item as an owned item of the list at `tokens`."""
    pointer = pointer_of(tokens)
    return tuple(OwnedEntry(pointer, item, in_array=True) for item in items)


def key_entries(tokens: list[str], values: dict) -> tuple[OwnedEntry, ...]:
    """Each key of `values` as an owned key of the object at `tokens`."""
    return tuple(OwnedEntry(pointer_of([*tokens, key]), value) for key, value in values.items())

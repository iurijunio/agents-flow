"""Merge kit keys into a project TOML file (Codex `.codex/config.toml`), line by line.

Kit keys go to a marker block at the top as dotted keys, except a key whose table the project
declares with a header (`[sandbox_workspace_write]`): it goes inside that table with a line mark.
Both are found again by their markers, so an update or a removal drops every earlier kit line.
A project value that differs is a conflict; the default keeps it, the `kit` choice replaces the
project line. Comments and the rest of the file stay as they are.
"""

import tomllib
from dataclasses import dataclass, field

from agents_flow.install.merge.markers import Markers, joined, without_block
from agents_flow.install.merge.pointer import parts, pointer_of
from agents_flow.install.merge.prior import FIRST_INSTALL, PriorState
from agents_flow.install.merge.result import (
    CHOICE_KIT,
    KIND_TOML,
    Conflict,
    MergeError,
    MergeResult,
    OwnedEntry,
)
from agents_flow.install.merge.text_style import NEW_FILE, apply_style, split_style
from agents_flow.install.merge.toml_lines import header_index, is_kit_line, key_index, kit_line, literal


@dataclass(frozen=True)
class TomlMerge:
    """One TOML merge: the file text before (None: absent), the kit entries, the block markers."""

    path: str
    before: str | None
    entries: tuple[OwnedEntry, ...]
    markers: Markers
    prior: PriorState = FIRST_INSTALL


@dataclass
class TomlEdit:
    """The project lines and kit block lines being built, with what the kit owns."""

    lines: list[str]
    block: list[str] = field(default_factory=list)
    owned: list[OwnedEntry] = field(default_factory=list)
    conflicts: list[Conflict] = field(default_factory=list)


def parse(path: str, text: str) -> dict:
    """The TOML data. Raise MergeError naming the file."""
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise MergeError(f"{path}: {error}") from error


def lookup(data: dict, tokens: list[str]) -> tuple[bool, object]:
    """(True, value) when the dotted key is set, else (False, None)."""
    current: object = data
    for token in tokens:
        if not isinstance(current, dict) or token not in current:
            return False, None
        current = current[token]
    return True, current


def blocking_key(data: dict, tokens: list[str]) -> str | None:
    """Pointer of the first project value on the way to the key's table that is not a table."""
    current: object = data
    for depth, token in enumerate(tokens[:-1]):
        if token not in current:
            return None
        current = current[token]
        if not isinstance(current, dict):
            return pointer_of(tokens[: depth + 1])
    return None


def place(edit: TomlEdit, entry: OwnedEntry) -> None:
    """Write a kit key the project does not set: inside its declared table, else in the block."""
    tokens = parts(entry.pointer)
    index = header_index(edit.lines, tuple(tokens[:-1])) if len(tokens) > 1 else None
    if index is None:
        edit.block.append(f"{'.'.join(tokens)} = {literal(entry.value)}")
    else:
        edit.lines.insert(index + 1, kit_line(tokens[-1], entry.value))
    edit.owned.append(entry)


def replace_project_line(edit: TomlEdit, entry: OwnedEntry, path: str) -> None:
    """The user chose the kit value: the project line takes it, with the kit line mark."""
    index = key_index(edit.lines, tuple(parts(entry.pointer)))
    if index is None:
        raise MergeError(f"{path}: set '{entry.pointer}' to {literal(entry.value)} by hand")
    edit.lines[index] = kit_line(edit.lines[index].split("=", 1)[0], entry.value)
    edit.owned.append(entry)


def apply(edit: TomlEdit, entry: OwnedEntry, data: dict, request: TomlMerge) -> None:
    """Apply one kit key against the project data."""
    blocker = blocking_key(data, parts(entry.pointer))
    if blocker is not None:
        edit.conflicts.append(Conflict(blocker, lookup(data, parts(blocker))[1], entry.value))
        if request.prior.choice(blocker) == CHOICE_KIT:
            raise MergeError(f"{request.path}: replace '{blocker}' with a table by hand")
        return
    found, current = lookup(data, parts(entry.pointer))
    if not found:
        place(edit, entry)
    elif current != entry.value:
        edit.conflicts.append(Conflict(entry.pointer, current, entry.value))
        if request.prior.choice(entry.pointer) == CHOICE_KIT:
            replace_project_line(edit, entry, request.path)


def checked(request: TomlMerge, text: str, owned: list[OwnedEntry]) -> str:
    """Parse the merged text back and check every owned key holds the kit value."""
    data = parse(request.path, text)
    for entry in owned:
        if lookup(data, parts(entry.pointer)) != (True, entry.value):
            raise MergeError(f"{request.path}: '{entry.pointer}' does not parse back")
    return text


def merge_toml(request: TomlMerge) -> MergeResult:
    """Merge the kit keys; no entries removes them. Raise MergeError on a file that cannot merge."""
    body, style = split_style(request.before) if request.before is not None else ("", NEW_FILE)
    project = [line for line in without_block(request.markers, body).split("\n") if not is_kit_line(line)]
    edit = TomlEdit(project)
    data = parse(request.path, "\n".join(project))
    for entry in request.entries:
        apply(edit, entry, data, request)
    block = request.markers.wrap("\n".join(edit.block)) if edit.block else ""
    text = checked(request, joined([block, "\n".join(edit.lines)]), edit.owned)
    created = request.before is None or request.prior.created
    if not text and created:
        after = None
    elif text == body:
        after = request.before
    else:
        after = apply_style(text, style)
    owned, conflicts = tuple(edit.owned), tuple(edit.conflicts)
    return MergeResult(request.path, KIND_TOML, request.before, after, owned, conflicts, created=created)

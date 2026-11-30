"""Apply and remove owned entries on a parsed JSON document (in place).

A key entry owns one value; an array entry owns one item of a list. The prior state decides what
the kit wrote before: only that is removed or replaced; anything else the project set is kept, and
a different project value is a conflict that the user's choice settles (default: keep theirs).
"""

from agents_flow.install.merge.pointer import assign, blocking_parent, lookup, parts, remove
from agents_flow.install.merge.prior import PriorState
from agents_flow.install.merge.result import CHOICE_KIT, Conflict, MergeError, OwnedEntry


def owned_list(document: dict, pointer: str) -> list | None:
    """The list at the pointer, None when missing; a value that is not a list raises MergeError."""
    found, value = lookup(document, pointer)
    if not found:
        return None
    if not isinstance(value, list):
        raise MergeError(f"'{pointer}' must be a list")
    return value


def remove_entry(document: dict, entry: OwnedEntry) -> None:
    """Remove what one entry owns: the last equal item of its list, or its key while unchanged."""
    if entry.in_array:
        found, items = lookup(document, entry.pointer)
        if not found or not isinstance(items, list) or entry.value not in items:
            return
        del items[len(items) - 1 - items[::-1].index(entry.value)]
        if not items:
            remove(document, entry.pointer)
        return
    found, value = lookup(document, entry.pointer)
    if found and value == entry.value:
        remove(document, entry.pointer)


def remove_stale(document: dict, prior: PriorState, entries: tuple[OwnedEntry, ...]) -> None:
    """Remove the entries the kit wrote before and no longer writes.

    A key the kit still writes is left for `apply_entry`, so it keeps its place in the object.
    """
    keys = {entry.pointer for entry in entries if not entry.in_array}
    for entry in prior.entries:
        if entry in entries or (not entry.in_array and entry.pointer in keys):
            continue
        remove_entry(document, entry)


def apply_item(document: dict, entry: OwnedEntry, prior: PriorState) -> OwnedEntry | None:
    """Add one list item when missing. Return the entry when the kit owns the item."""
    items = owned_list(document, entry.pointer)
    if items is None:
        assign(document, entry.pointer, [entry.value])
        return entry
    if entry.value in items:
        return entry if prior.owns_item(entry.pointer, entry.value) else None
    items.append(entry.value)
    return entry


def apply_key(
    document: dict, entry: OwnedEntry, prior: PriorState
) -> tuple[OwnedEntry | None, Conflict | None]:
    """Set one key. Return the owned entry (None: the value is the project's) and any conflict."""
    found, current = lookup(document, entry.pointer)
    was_owned, old = prior.owned_value(entry.pointer)
    if not found or (was_owned and current == old):
        assign(document, entry.pointer, entry.value)
        return entry, None
    if current == entry.value:
        return (entry if was_owned else None), None
    conflict = Conflict(entry.pointer, current, entry.value)
    if prior.choice(entry.pointer) != CHOICE_KIT:
        return None, conflict
    assign(document, entry.pointer, entry.value)
    return entry, conflict


def blocked_at(document: dict, entry: OwnedEntry) -> str | None:
    """Pointer of a project value in the entry's way: a parent that is not an object, or a value
    that is not a list where the kit adds a list item. None when the entry can apply."""
    parent = blocking_parent(document, entry.pointer)
    if parent is not None or not entry.in_array:
        return parent
    found, value = lookup(document, entry.pointer)
    return entry.pointer if found and not isinstance(value, list) else None


def kit_value_at(entry: OwnedEntry, pointer: str) -> object:
    """What the kit would put at `pointer` (the entry's own pointer or one of its parents)."""
    value: object = [entry.value] if entry.in_array else entry.value
    for token in reversed(parts(entry.pointer)[len(parts(pointer)) :]):
        value = {token: value}
    return value


def apply_blocked(
    document: dict, entry: OwnedEntry, pointer: str, prior: PriorState
) -> tuple[OwnedEntry | None, Conflict]:
    """A project value of another type is in the way: a conflict; the kit choice replaces it."""
    kit_value = kit_value_at(entry, pointer)
    conflict = Conflict(pointer, lookup(document, pointer)[1], kit_value)
    if prior.choice(pointer) != CHOICE_KIT:
        return None, conflict
    assign(document, pointer, kit_value)
    return entry, conflict


def apply_one(
    document: dict, entry: OwnedEntry, prior: PriorState
) -> tuple[OwnedEntry | None, Conflict | None]:
    """Apply one kit entry. Return the owned entry (None: not the kit's) and any conflict."""
    pointer = blocked_at(document, entry)
    if pointer is not None:
        return apply_blocked(document, entry, pointer, prior)
    if entry.in_array:
        return apply_item(document, entry, prior), None
    return apply_key(document, entry, prior)


def apply_entries(
    document: dict, entries: tuple[OwnedEntry, ...], prior: PriorState
) -> tuple[tuple[OwnedEntry, ...], tuple[Conflict, ...]]:
    """Apply every kit entry in order. Return the entries the kit owns and the conflicts, one per
    pointer (several kit keys under one blocking value report it once)."""
    owned: list[OwnedEntry] = []
    conflicts: dict[str, Conflict] = {}
    for entry in entries:
        result, conflict = apply_one(document, entry, prior)
        owned.extend([result] if result else [])
        if conflict and conflict.pointer not in conflicts:
            conflicts[conflict.pointer] = conflict
    return tuple(owned), tuple(conflicts.values())


def missing_entries(document: dict, entries: tuple[OwnedEntry, ...]) -> tuple[OwnedEntry, ...]:
    """The entries the document does not hold (a manual file the user has not finished)."""
    missing = []
    for entry in entries:
        found, value = lookup(document, entry.pointer)
        held = isinstance(value, list) and entry.value in value if entry.in_array else value == entry.value
        if not (found and held):
            missing.append(entry)
    return tuple(missing)

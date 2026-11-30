"""RFC 6901 JSON pointers over nested objects (the merges never point inside arrays)."""

from agents_flow.install.merge.result import MergeError


def parts(pointer: str) -> list[str]:
    """The unescaped reference tokens of a pointer; "" is the whole document."""
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise MergeError(f"JSON pointer must start with '/': {pointer!r}")
    return [token.replace("~1", "/").replace("~0", "~") for token in pointer[1:].split("/")]


def pointer_of(tokens: list[str]) -> str:
    """The pointer for a list of reference tokens."""
    return "".join("/" + token.replace("~", "~0").replace("/", "~1") for token in tokens)


def blocking_parent(document: dict, pointer: str) -> str | None:
    """Pointer of the first value on the way to the pointer's parent that is not an object."""
    tokens = parts(pointer)
    current: object = document
    for depth, token in enumerate(tokens[:-1]):
        if token not in current:
            return None
        current = current[token]
        if not isinstance(current, dict):
            return pointer_of(tokens[: depth + 1])
    return None


def parent_object(document: dict, tokens: list[str], create: bool) -> dict | None:
    """The object holding the last token; missing objects are made when `create`, else None.

    A value on the path that is not an object gives None for a read; for a write (`create`) it
    raises MergeError naming its pointer (callers settle it as a conflict first).
    """
    current = document
    for depth, token in enumerate(tokens[:-1]):
        if token not in current:
            if not create:
                return None
            current[token] = {}
        current = current[token]
        if not isinstance(current, dict):
            if not create:
                return None
            raise MergeError(f"'{pointer_of(tokens[: depth + 1])}' must be an object")
    return current


def lookup(document: dict, pointer: str) -> tuple[bool, object]:
    """(True, value) when the pointer resolves, else (False, None)."""
    tokens = parts(pointer)
    if not tokens:
        return True, document
    parent = parent_object(document, tokens, create=False)
    if parent is None or tokens[-1] not in parent:
        return False, None
    return True, parent[tokens[-1]]


def assign(document: dict, pointer: str, value: object) -> None:
    """Set the value at the pointer, making missing parent objects."""
    tokens = parts(pointer)
    parent = parent_object(document, tokens, create=True)
    parent[tokens[-1]] = value


def remove(document: dict, pointer: str) -> None:
    """Delete the key at the pointer, then every parent object left empty by it."""
    tokens = parts(pointer)
    while tokens:
        parent = parent_object(document, tokens, create=False)
        if parent is None or tokens[-1] not in parent:
            return
        del parent[tokens[-1]]
        if parent or parent is document:
            return
        tokens = tokens[:-1]

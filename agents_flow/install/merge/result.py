"""Result types shared by every merge: what the kit owns in a file and what conflicts."""

from dataclasses import dataclass

KIND_JSON = "json"
KIND_TOML = "toml"
KIND_MARKERS = "markers"
KIND_MANUAL = "manual"
CHOICE_USER = "user"
CHOICE_KIT = "kit"


class MergeError(ValueError):
    """A merged file does not parse back, or a project file cannot be merged."""


@dataclass(frozen=True)
class OwnedEntry:
    """What the kit wrote in a shared file.

    `pointer` is an RFC 6901 JSON pointer to a key, or to an array; with `in_array` the value
    is one item of that array.
    """

    pointer: str
    value: object
    in_array: bool = False


@dataclass(frozen=True)
class Conflict:
    """A project value that differs from the kit value at the same pointer."""

    pointer: str
    user_value: object
    kit_value: object


@dataclass(frozen=True)
class MergeResult:
    """The outcome of merging kit content into one project file.

    `before` is None when the file is absent; `after` is None when the file must be deleted;
    for the manual kind `after` equals `before` and `snippet` holds the text the user adds.
    """

    path: str
    kind: str
    before: str | None
    after: str | None
    entries: tuple[OwnedEntry, ...]
    conflicts: tuple[Conflict, ...]
    snippet: str = ""
    created: bool = False

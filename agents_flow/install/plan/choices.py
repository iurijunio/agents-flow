"""What earlier runs left plus the user's new answers: one source for the merges and the plan."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from agents_flow.install.manifest import Manifest, SharedFile, read_manifest, read_pending
from agents_flow.install.merge.prior import PriorState


@dataclass(frozen=True)
class Choices:
    """The user's answers, as data: kit file path -> choice, shared path -> pointer -> choice.

    A choice is "user" (keep the project's) or "kit". Missing answers keep earlier choices, then "user".
    """

    files: Mapping[str, str] = field(default_factory=dict)
    shared: Mapping[str, Mapping[str, str]] = field(default_factory=dict)


@dataclass(frozen=True)
class Previous:
    """The manifest of the last finished run and the shared files an unfinished run created."""

    manifest: Manifest | None = None
    pending: frozenset[str] = frozenset()

    def shared_file(self, path: str) -> SharedFile | None:
        """Manifest record of a shared file, if any."""
        return self.manifest.shared.get(path) if self.manifest else None


def read_previous(root: Path) -> Previous:
    """Read the manifest and the pending record once, for the merges and the plan."""
    return Previous(read_manifest(root), read_pending(root))


def file_choices(previous: Previous, path: str, choices: Choices) -> dict[str, str]:
    """Conflict choices of one shared file: earlier ones, overridden by the new answers."""
    item = previous.shared_file(path)
    return {**(item.choices if item else {}), **choices.shared.get(path, {})}


def was_created(previous: Previous, path: str) -> bool:
    """True when the kit created the shared file in an earlier run."""
    item = previous.shared_file(path)
    return path in previous.pending or (item is not None and item.created)


def merge_prior(previous: Previous, path: str, choices: Choices) -> PriorState:
    """The prior state a merge of `path` takes: owned entries, conflict choices, created flag."""
    item = previous.shared_file(path)
    entries = item.entries if item else ()
    return PriorState(entries, file_choices(previous, path, choices), was_created(previous, path))

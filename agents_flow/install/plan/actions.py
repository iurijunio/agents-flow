"""Plan actions: what the installer will do to each path, with a short diff."""

from collections.abc import Iterable
from dataclasses import dataclass

from agents_flow.install.plan.diff import short_diff

CREATE = "create"
CHANGE = "change"
SKIP = "skip"
REMOVE = "remove"
CONFLICT = "conflict"
MANUAL = "manual"
WRITING_KINDS = (CREATE, CHANGE, REMOVE)

# Reason codes in `Action.note`; the command layer turns them into text.
RESTORED = "restored"
KIT_TAKEN = "kit-taken"
USER_KEPT = "user-kept"
UNOWNED_KEPT = "unowned-kept"
EDITED_KEPT = "edited-kept"
HOOK_KEPT = "hook-kept"
REMOVE_BY_HAND = "remove-by-hand"


@dataclass(frozen=True)
class Action:
    """One step of a plan for one project-relative path.

    A `conflict` never writes: it reports what was kept. For a shared file conflict `pointer`
    names the key and `before`/`after` hold the user's and the kit's values as JSON. A `manual`
    action carries the snippet the user adds in `detail` (or removes, with the note
    `REMOVE_BY_HAND`). `git_hook`: the file is a git hook; it is made executable and its folder is
    never pruned.
    """

    kind: str
    path: str
    before: str | None = None
    after: str | None = None
    diff: str = ""
    note: str = ""
    pointer: str = ""
    detail: str = ""
    git_hook: bool = False

    @property
    def writes(self) -> bool:
        """True when applying the action touches the disk."""
        return self.kind in WRITING_KINDS


@dataclass(frozen=True)
class Plan:
    """Ordered actions; the manifest action is always last.

    `created`: shared files this plan creates; apply records them before any write.
    """

    actions: tuple[Action, ...]
    created: frozenset[str] = frozenset()

    def of_kind(self, *kinds: str) -> tuple[Action, ...]:
        """Actions of the given kinds, in plan order."""
        return tuple(action for action in self.actions if action.kind in kinds)

    @property
    def writes_anything(self) -> bool:
        """True when applying the plan changes the disk."""
        return any(action.writes for action in self.actions)


def file_action(path: str, before: str | None, after: str | None, note: str = "") -> Action:
    """Create, change, skip or remove a whole file, from its text before and after."""
    if before == after:
        kind = SKIP
    elif after is None:
        kind = REMOVE
    else:
        kind = CREATE if before is None else CHANGE
    diff = "" if kind == SKIP else short_diff(path, before, after)
    return Action(kind, path, before, after, diff, note)


def check_unique_paths(actions: Iterable[Action]) -> None:
    """Raise ValueError when two whole-file actions target the same path."""
    seen: set[str] = set()
    for action in actions:
        if action.pointer:
            continue
        if action.path in seen:
            raise ValueError(f"two plan actions for {action.path}")
        seen.add(action.path)

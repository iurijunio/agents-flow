"""Plan the whole files the kit owns: create, change, keep the user's edits, retire old ones."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from agents_flow.install.manifest import sha256_text
from agents_flow.install.merge.result import CHOICE_KIT, CHOICE_USER
from agents_flow.install.plan.actions import (
    CONFLICT,
    EDITED_KEPT,
    KIT_TAKEN,
    REMOVE,
    RESTORED,
    UNOWNED_KEPT,
    Action,
    file_action,
)
from agents_flow.install.plan.diff import short_diff
from agents_flow.install.writer import read_project_text


@dataclass(frozen=True)
class KitFiles:
    """Input of the kit file plan.

    `rendered`: path -> text the kit writes now (empty for uninstall). `owned`: path -> sha256
    from the previous manifest. `choices`: path -> "user" | "kit" for edited or foreign files.
    """

    root: Path
    rendered: Mapping[str, str]
    owned: Mapping[str, str] = field(default_factory=dict)
    choices: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class KitFile:
    """One path as the plan sees it: the kit text, the owned hash and the text on disk."""

    path: str
    kit: str | None
    owned: str | None
    disk: str | None


def kit_file_actions(request: KitFiles) -> tuple[tuple[Action, ...], dict[str, str]]:
    """Actions for every rendered or owned path, and the `files` map of the next manifest."""
    actions: list[Action] = []
    files: dict[str, str] = {}
    for path in sorted({*request.rendered, *request.owned}):
        item = KitFile(
            path, request.rendered.get(path), request.owned.get(path), read_project_text(request.root, path)
        )
        choice = request.choices.get(path, CHOICE_USER)
        if item.kit is None:
            action, digest = retired_action(item, choice)
        else:
            action, digest = kit_file_action(item, item.kit, choice)
        if action is not None:
            actions.append(action)
        if digest is not None:
            files[path] = digest
    return tuple(actions), files


def kit_file_action(item: KitFile, kit: str, choice: str) -> tuple[Action, str | None]:
    """Plan a file the kit writes now as `kit`. A user's edit is kept unless they take the kit's."""
    new_hash = sha256_text(kit)
    if item.disk is None or item.disk == kit:
        note = RESTORED if item.disk is None and item.owned else ""
        return file_action(item.path, item.disk, kit, note), new_hash
    if item.owned == sha256_text(item.disk):
        return file_action(item.path, item.disk, kit), new_hash
    if choice == CHOICE_KIT:
        return file_action(item.path, item.disk, kit, KIT_TAKEN), new_hash
    note = EDITED_KEPT if item.owned else UNOWNED_KEPT
    action = Action(CONFLICT, item.path, item.disk, kit, short_diff(item.path, item.disk, kit), note)
    return action, item.owned


def retired_action(item: KitFile, choice: str) -> tuple[Action | None, None]:
    """Plan an owned file the kit no longer writes. An edited one is kept and released."""
    if item.disk is None:
        return None, None
    if item.owned == sha256_text(item.disk):
        return Action(REMOVE, item.path, item.disk, None, short_diff(item.path, item.disk, None)), None
    if choice == CHOICE_KIT:
        diff = short_diff(item.path, item.disk, None)
        return Action(REMOVE, item.path, item.disk, None, diff, KIT_TAKEN), None
    return Action(CONFLICT, item.path, item.disk, None, "", EDITED_KEPT), None

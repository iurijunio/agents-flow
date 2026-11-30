"""Plan the user files the kit merges into, from the merge results."""

import json
from collections.abc import Mapping, Sequence

from agents_flow.install.manifest import SharedFile
from agents_flow.install.merge.result import CHOICE_KIT, CHOICE_USER, KIND_MANUAL, Conflict, MergeResult
from agents_flow.install.plan.actions import CONFLICT, KIT_TAKEN, MANUAL, USER_KEPT, Action, file_action
from agents_flow.install.plan.choices import Choices, Previous, file_choices, was_created


def shared_actions(
    merges: Sequence[MergeResult], previous: Previous, choices: Choices
) -> tuple[tuple[Action, ...], dict[str, SharedFile]]:
    """Actions for every merge result, and the `shared` map of the next manifest.

    Every shared file of the previous manifest needs a result, so stale kit entries are removed.
    """
    owned = previous.manifest.shared if previous.manifest else {}
    missing = sorted(set(owned) - {result.path for result in merges})
    if missing:
        raise ValueError(f"no merge result for shared files: {', '.join(missing)}")
    actions: list[Action] = []
    shared: dict[str, SharedFile] = {}
    for result in merges:
        current = file_choices(previous, result.path, choices)
        actions.extend(merge_actions(result, current))
        if result.after is not None:
            created = result.created or was_created(previous, result.path)
            shared[result.path] = shared_record(result, created, current)
    return tuple(actions), shared


def merge_actions(result: MergeResult, choices: Mapping[str, str]) -> list[Action]:
    """The file action of one merge result, then one report action per conflict."""
    if result.kind == KIND_MANUAL:
        first = Action(MANUAL, result.path, result.before, result.before, detail=result.snippet)
    else:
        first = file_action(result.path, result.before, result.after)
    return [first, *(conflict_action(result.path, item, choices) for item in result.conflicts)]


def conflict_action(path: str, conflict: Conflict, choices: Mapping[str, str]) -> Action:
    """Report one key where the project value differs from the kit value."""
    note = KIT_TAKEN if choices.get(conflict.pointer, CHOICE_USER) == CHOICE_KIT else USER_KEPT
    return Action(
        CONFLICT,
        path,
        json.dumps(conflict.user_value),
        json.dumps(conflict.kit_value),
        note=note,
        pointer=conflict.pointer,
    )


def shared_record(result: MergeResult, created: bool, choices: Mapping[str, str]) -> SharedFile:
    """Manifest entry of a merged file: owned entries, the created flag and conflict choices."""
    recorded = {item.pointer: choices.get(item.pointer, CHOICE_USER) for item in result.conflicts}
    return SharedFile(result.kind, created, tuple(result.entries), recorded)


def created_paths(merges: Sequence[MergeResult]) -> frozenset[str]:
    """Shared files this run creates, recorded before any write so a rerun keeps the flag."""
    return frozenset(result.path for result in merges if result.created and result.after is not None)

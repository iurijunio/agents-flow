"""Build the uninstall plan: kit files, kit entries, kit folders, then the manifest."""

from collections.abc import Iterable, Mapping
from pathlib import Path, PurePosixPath

from agents_flow.config.paths import (
    DATA_FOLDER,
    MANIFEST_FILE,
    PATH_RULES_FOLDER,
    RULES_COPY,
    RUNTIME_FOLDER,
    STATE_FOLDER,
)
from agents_flow.install.manifest import ManifestError
from agents_flow.install.merge.result import MergeResult
from agents_flow.install.plan.actions import REMOVE, Action, Plan, check_unique_paths
from agents_flow.install.plan.choices import Choices, Previous
from agents_flow.install.plan.kit_files import KitFiles, kit_file_actions
from agents_flow.install.plan.project_files import files_under
from agents_flow.install.plan.shared_files import shared_actions

KIT_FOLDERS = (
    RUNTIME_FOLDER.as_posix(),
    PurePosixPath(DATA_FOLDER, STATE_FOLDER).as_posix(),
    PurePosixPath(DATA_FOLDER, PATH_RULES_FOLDER).as_posix(),
    RULES_COPY.as_posix(),
)


def build_uninstall_plan(
    root: Path, previous: Previous, merges: tuple[MergeResult, ...], choices: Mapping[str, str] | None = None
) -> Plan:
    """Plan the removal of everything the manifest owns.

    `previous`: `read_previous(root)`. `merges`: one result per shared file of the manifest, made
    with no kit entries. `choices`: kit file path -> "kit" removes a file the user edited.
    """
    manifest = previous.manifest
    if manifest is None:
        raise ManifestError("the kit is not installed here: no manifest")
    file_actions, _ = kit_file_actions(KitFiles(root, {}, manifest.files, choices or {}))
    merge_actions, _ = shared_actions(merges, previous, Choices())
    planned = {action.path for action in (*file_actions, *merge_actions)}
    actions = (
        *file_actions,
        *merge_actions,
        *folder_actions(root, planned),
        Action(REMOVE, MANIFEST_FILE.as_posix()),
    )
    check_unique_paths(actions)
    return Plan(actions)


def folder_actions(root: Path, planned: Iterable[str]) -> list[Action]:
    """Remove every file left in the kit folders that no other action covers."""
    skip = {*planned, MANIFEST_FILE.as_posix()}
    found = (path for folder in KIT_FOLDERS for path in files_under(root, folder))
    return [Action(REMOVE, path) for path in found if path not in skip]

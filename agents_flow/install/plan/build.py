"""Build the install or update plan from kit files, merge results and the previous run."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from agents_flow.config.paths import MANIFEST_FILE
from agents_flow.install.manifest import Install, Machine, Manifest, manifest_text
from agents_flow.install.merge.result import MergeResult
from agents_flow.install.plan.actions import Action, Plan, check_unique_paths, file_action
from agents_flow.install.plan.choices import Choices, Previous
from agents_flow.install.plan.kit_files import KitFiles, kit_file_actions
from agents_flow.install.plan.machine import machine_action
from agents_flow.install.plan.shared_files import created_paths, shared_actions
from agents_flow.install.writer import read_project_text


@dataclass(frozen=True)
class PlanInput:
    """Everything an install or update plan needs.

    `kit_files`: project-relative path -> text the kit owns whole. `merges`: one result per
    shared file, made with `merge_prior(previous, path, choices)`. `previous`: `read_previous(root)`,
    the same read the merges used.
    """

    root: Path
    install: Install
    kit_files: Mapping[str, str]
    merges: tuple[MergeResult, ...]
    machine: Machine
    previous: Previous = field(default_factory=Previous)
    choices: Choices = field(default_factory=Choices)


def build_plan(request: PlanInput) -> Plan:
    """Plan an install or an update: kit files, shared files, machine file, manifest last."""
    manifest = request.previous.manifest
    files_input = KitFiles(
        request.root, request.kit_files, manifest.files if manifest else {}, request.choices.files
    )
    file_actions, files = kit_file_actions(files_input)
    merge_actions, shared = shared_actions(request.merges, request.previous, request.choices)
    actions = (
        *file_actions,
        *merge_actions,
        machine_action(request.root, request.machine),
        manifest_action(request.root, Manifest(request.install, files, shared)),
    )
    check_unique_paths(actions)
    return Plan(actions, created_paths(request.merges))


def manifest_action(root: Path, manifest: Manifest) -> Action:
    """Write the next manifest."""
    path = MANIFEST_FILE.as_posix()
    return file_action(path, read_project_text(root, path), manifest_text(manifest))

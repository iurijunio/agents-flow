"""Manifest and update scenarios at the plan level."""

import json
from pathlib import Path

import pytest

from agents_flow.config.paths import MACHINE_FILE, MANIFEST_FILE
from agents_flow.install.manifest import (
    Install,
    Machine,
    machine_text,
    read_machine,
    read_manifest,
    sha256_text,
)
from agents_flow.install.merge.json_merge import JsonMerge, merge_json
from agents_flow.install.merge.result import MergeResult, OwnedEntry
from agents_flow.install.plan import apply as apply_module
from agents_flow.install.plan.actions import CONFLICT, CREATE, EDITED_KEPT, SKIP
from agents_flow.install.plan.apply import apply_plan
from agents_flow.install.plan.build import PlanInput, build_plan
from agents_flow.install.plan.choices import Choices, merge_prior, read_previous
from agents_flow.install.plan.machine import machine_drift
from tests.install.plan.files import put, read

AGENT = ".claude/agents/reviewer.md"
SETTINGS = ".claude/settings.json"
OWN_HOOK = {"hooks": [{"type": "command", "command": "make lint"}]}


def hook(command: str) -> OwnedEntry:
    return OwnedEntry("/hooks/Stop", {"hooks": [{"type": "command", "command": command}]}, True)


def settings_merge(root: Path, entry: OwnedEntry) -> MergeResult:
    before = read(root, SETTINGS) if (root / SETTINGS).is_file() else None
    prior = merge_prior(read_previous(root), SETTINGS, Choices())
    return merge_json(JsonMerge(SETTINGS, before, (entry,), prior))


def plan_for(root: Path, install: Install, machine: Machine, kit_files: dict, merges: tuple = ()):
    return build_plan(PlanInput(root, install, kit_files, merges, machine, read_previous(root)))


def test_first_install_creates_files_and_writes_the_manifest_last(tmp_path, install, machine):
    plan = plan_for(tmp_path, install, machine, {AGENT: "kit\n"})
    assert [action.kind for action in plan.actions] == [CREATE, CREATE, CREATE]
    assert plan.actions[-1].path == MANIFEST_FILE.as_posix()
    apply_plan(tmp_path, plan)
    assert read_manifest(tmp_path).files == {AGENT: sha256_text("kit\n")}
    rerun = plan_for(tmp_path, install, machine, {AGENT: "kit\n"})
    assert not rerun.writes_anything
    assert rerun.actions[-1].kind == SKIP


def test_owned_entries_old_hook_goes_and_project_hooks_stay(tmp_path, install, machine):
    put(tmp_path, SETTINGS, json.dumps({"hooks": {"Stop": [OWN_HOOK]}}, indent=2) + "\n")
    first = settings_merge(tmp_path, hook("python3 old.py"))
    apply_plan(tmp_path, plan_for(tmp_path, install, machine, {}, (first,)))
    second = settings_merge(tmp_path, hook("python3 new.py"))
    apply_plan(tmp_path, plan_for(tmp_path, install, machine, {}, (second,)))
    stop = json.loads(read(tmp_path, SETTINGS))["hooks"]["Stop"]
    commands = [item["hooks"][0]["command"] for item in stop]
    assert sorted(commands) == ["make lint", "python3 new.py"]
    assert read_manifest(tmp_path).shared[SETTINGS].entries == (hook("python3 new.py"),)


def test_edited_kit_file_keeps_the_user_text_and_reports_a_conflict(tmp_path, install, machine):
    apply_plan(tmp_path, plan_for(tmp_path, install, machine, {AGENT: "kit v1\n"}))
    put(tmp_path, AGENT, "my text\n")
    plan = plan_for(tmp_path, install, machine, {AGENT: "kit v2\n"})
    (conflict,) = plan.of_kind(CONFLICT)
    assert (conflict.path, conflict.note) == (AGENT, EDITED_KEPT)
    assert "-my text\n+kit v2\n" in conflict.diff
    apply_plan(tmp_path, plan)
    assert read(tmp_path, AGENT) == "my text\n"
    assert read_manifest(tmp_path).files[AGENT] == sha256_text("kit v1\n")


def test_another_machine_is_named_and_update_fixes_it(tmp_path, install, machine):
    apply_plan(tmp_path, plan_for(tmp_path, install, machine, {}))
    other = Machine("/other/bin/python3", machine.project_root)
    put(tmp_path, MACHINE_FILE.as_posix(), machine_text(other))
    assert machine_drift(read_machine(tmp_path), machine) == ("python_path",)
    apply_plan(tmp_path, plan_for(tmp_path, install, machine, {}))
    assert machine_drift(read_machine(tmp_path), machine) == ()


def test_created_flag_survives_a_run_that_failed_before_the_manifest(
    tmp_path, install, machine, monkeypatch: pytest.MonkeyPatch
):
    real_apply = apply_module.apply_action

    def fail_on_manifest(action, path, base):
        if action.path == MANIFEST_FILE.as_posix():
            raise OSError("disk full")
        real_apply(action, path, base)

    monkeypatch.setattr(apply_module, "apply_action", fail_on_manifest)
    with pytest.raises(OSError, match="disk full"):
        apply_plan(tmp_path, plan_for(tmp_path, install, machine, {}, (settings_merge(tmp_path, hook("x")),)))
    monkeypatch.undo()
    rerun = settings_merge(tmp_path, hook("x"))
    assert rerun.created
    apply_plan(tmp_path, plan_for(tmp_path, install, machine, {}, (rerun,)))
    assert read_manifest(tmp_path).shared[SETTINGS].created
    assert read_previous(tmp_path).pending == frozenset()


def test_shared_file_and_kit_file_on_one_path_is_an_error(tmp_path, install, machine):
    merged = settings_merge(tmp_path, hook("x"))
    with pytest.raises(ValueError, match="two plan actions"):
        plan_for(tmp_path, install, machine, {SETTINGS: "{}"}, (merged,))

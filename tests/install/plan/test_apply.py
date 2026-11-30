import stat
import sys
from pathlib import Path

import pytest

from agents_flow.config.paths import MANIFEST_FILE
from agents_flow.install.plan.actions import CHANGE, CONFLICT, CREATE, REMOVE, Action, Plan
from agents_flow.install.plan.apply import StalePlanError, apply_plan
from tests.install.plan.files import put, read

MANIFEST = MANIFEST_FILE.as_posix()


def test_apply_writes_exact_text_and_skips_reports(tmp_path: Path):
    plan = Plan((Action(CREATE, "a/b.json", after="{}\r\n"), Action(CONFLICT, "c.md", after="kit")))
    apply_plan(tmp_path, plan)
    assert read(tmp_path, "a/b.json") == "{}\r\n"
    assert not (tmp_path / "c.md").exists()


def test_apply_checks_every_path_before_writing(tmp_path: Path):
    plan = Plan((Action(CREATE, "good.md", after="x"), Action(CREATE, "../bad.md", after="x")))
    with pytest.raises(ValueError, match="outside the target"):
        apply_plan(tmp_path, plan)
    assert not (tmp_path / "good.md").exists()


def test_apply_writes_the_manifest_after_every_file(tmp_path: Path):
    put(tmp_path, "blocker", "a file where a folder must go")
    plan = Plan((Action(CREATE, MANIFEST, after="{}"), Action(CREATE, "blocker/x.md", after="x")))
    with pytest.raises(OSError):
        apply_plan(tmp_path, plan)
    assert not (tmp_path / MANIFEST).exists()


def test_remove_prunes_empty_folders_and_is_safe_to_rerun(tmp_path: Path):
    put(tmp_path, "a/b/c.md", "x")
    put(tmp_path, "a/keep.md", "x")
    plan = Plan((Action(REMOVE, "a/b/c.md"),))
    apply_plan(tmp_path, plan)
    apply_plan(tmp_path, plan)
    assert not (tmp_path / "a/b").exists()
    assert (tmp_path / "a/keep.md").exists()


def test_a_change_without_text_is_refused(tmp_path: Path):
    with pytest.raises(ValueError, match="has no text"):
        apply_plan(tmp_path, Plan((Action(CHANGE, "a.md", before=None),)))


def test_apply_refuses_a_file_changed_after_the_plan(tmp_path: Path):
    put(tmp_path, "a.md", "edited meanwhile")
    plan = Plan((Action(CHANGE, "a.md", before="old", after="new"), Action(CREATE, "b.md", after="x")))
    with pytest.raises(StalePlanError, match="changed after the plan"):
        apply_plan(tmp_path, plan)
    assert not (tmp_path / "b.md").exists()
    with pytest.raises(StalePlanError, match="changed after the plan"):
        apply_plan(tmp_path, Plan((Action(CREATE, "a.md", after="x"),)))


def test_git_hook_is_executable_and_its_folder_is_kept(tmp_path: Path):
    apply_plan(tmp_path, Plan((Action(CREATE, "hooks/pre-commit", after="#!/bin/sh\n", git_hook=True),)))
    hook = tmp_path / "hooks" / "pre-commit"
    assert sys.platform == "win32" or hook.stat().st_mode & stat.S_IXUSR  # Windows keeps no exec bit
    apply_plan(tmp_path, Plan((Action(REMOVE, "hooks/pre-commit", before="#!/bin/sh\n", git_hook=True),)))
    assert not hook.exists()
    assert (tmp_path / "hooks").is_dir()

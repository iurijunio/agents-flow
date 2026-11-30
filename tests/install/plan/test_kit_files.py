from pathlib import Path

from agents_flow.install.manifest import sha256_text
from agents_flow.install.plan.actions import (
    CHANGE,
    CONFLICT,
    CREATE,
    EDITED_KEPT,
    KIT_TAKEN,
    REMOVE,
    RESTORED,
    SKIP,
    UNOWNED_KEPT,
)
from agents_flow.install.plan.kit_files import KitFiles, kit_file_actions
from tests.install.plan.files import put

PATH = ".claude/agents/reviewer.md"


def plan_one(root: Path, owned: dict, choices: dict | None = None, kit: str | None = "new\n"):
    rendered = {} if kit is None else {PATH: kit}
    actions, files = kit_file_actions(KitFiles(root, rendered, owned, choices or {}))
    return (actions[0] if actions else None), files


def test_new_file_is_created_and_owned(tmp_path: Path):
    action, files = plan_one(tmp_path, {})
    assert action.kind == CREATE
    assert files == {PATH: sha256_text("new\n")}


def test_unedited_owned_file_changes(tmp_path: Path):
    put(tmp_path, PATH, "old\n")
    action, files = plan_one(tmp_path, {PATH: sha256_text("old\n")})
    assert (action.kind, action.note) == (CHANGE, "")
    assert files[PATH] == sha256_text("new\n")


def test_equal_file_is_skipped(tmp_path: Path):
    put(tmp_path, PATH, "new\n")
    assert plan_one(tmp_path, {})[0].kind == SKIP


def test_deleted_owned_file_comes_back(tmp_path: Path):
    action, _ = plan_one(tmp_path, {PATH: sha256_text("old\n")})
    assert (action.kind, action.note) == (CREATE, RESTORED)


def test_edited_file_is_a_conflict_that_keeps_ownership(tmp_path: Path):
    put(tmp_path, PATH, "mine\n")
    action, files = plan_one(tmp_path, {PATH: sha256_text("old\n")})
    assert (action.kind, action.note) == (CONFLICT, EDITED_KEPT)
    assert "-mine\n+new\n" in action.diff
    assert files == {PATH: sha256_text("old\n")}


def test_edited_file_takes_the_kit_text_on_choice(tmp_path: Path):
    put(tmp_path, PATH, "mine\n")
    action, files = plan_one(tmp_path, {PATH: sha256_text("old\n")}, {PATH: "kit"})
    assert (action.kind, action.note, action.after) == (CHANGE, KIT_TAKEN, "new\n")
    assert files == {PATH: sha256_text("new\n")}


def test_foreign_file_is_kept_and_not_owned(tmp_path: Path):
    put(tmp_path, PATH, "theirs\n")
    action, files = plan_one(tmp_path, {})
    assert (action.kind, action.note) == (CONFLICT, UNOWNED_KEPT)
    assert files == {}


def test_retired_file_is_removed_unless_edited(tmp_path: Path):
    put(tmp_path, PATH, "old\n")
    action, files = plan_one(tmp_path, {PATH: sha256_text("old\n")}, kit=None)
    assert (action.kind, files) == (REMOVE, {})
    put(tmp_path, PATH, "mine\n")
    action, files = plan_one(tmp_path, {PATH: sha256_text("old\n")}, kit=None)
    assert (action.kind, action.note, files) == (CONFLICT, EDITED_KEPT, {})
    action, _ = plan_one(tmp_path, {PATH: sha256_text("old\n")}, {PATH: "kit"}, kit=None)
    assert (action.kind, action.note) == (REMOVE, KIT_TAKEN)


def test_retired_file_already_gone_has_no_action(tmp_path: Path):
    assert plan_one(tmp_path, {PATH: sha256_text("old\n")}, kit=None) == (None, {})

import pytest

from agents_flow.install.manifest import Install, KitVersion, Manifest, SharedFile
from agents_flow.install.merge.result import Conflict, MergeResult, OwnedEntry
from agents_flow.install.plan.actions import CHANGE, CONFLICT, CREATE, KIT_TAKEN, MANUAL, REMOVE, USER_KEPT
from agents_flow.install.plan.choices import Choices, Previous
from agents_flow.install.plan.shared_files import created_paths, shared_actions

PATH = ".claude/settings.json"
ENTRY = OwnedEntry("/sandbox/enabled", True)
NONE = Previous()
OLD = "{}\n"
NEW = "{ }\n"


def owning(item: SharedFile) -> Previous:
    install = Install(KitVersion("0.1.0", "abc"), ("claude",), "python3")
    return Previous(Manifest(install, {}, {PATH: item}))


def result(before, after, conflicts=(), **extra) -> MergeResult:
    return MergeResult(PATH, extra.pop("kind", "json"), before, after, (ENTRY,), conflicts, **extra)


def test_created_file_is_recorded_with_its_entries():
    actions, shared = shared_actions([result(None, OLD, created=True)], NONE, Choices())
    assert [action.kind for action in actions] == [CREATE]
    assert shared == {PATH: SharedFile("json", True, (ENTRY,), {})}


def test_created_flag_survives_an_update_and_an_unfinished_run():
    _, shared = shared_actions([result(OLD, NEW)], owning(SharedFile("json", True)), Choices())
    assert shared[PATH].created
    _, shared = shared_actions([result(OLD, NEW)], Previous(pending=frozenset({PATH})), Choices())
    assert shared[PATH].created


def test_conflicts_are_reported_and_choices_recorded():
    conflicts = (Conflict("/a", False, True), Conflict("/b", 1, 2))
    answers = Choices(shared={PATH: {"/b": "kit"}})
    actions, shared = shared_actions([result(OLD, NEW, conflicts)], NONE, answers)
    assert [(action.kind, action.pointer, action.note) for action in actions] == [
        (CHANGE, "", ""),
        (CONFLICT, "/a", USER_KEPT),
        (CONFLICT, "/b", KIT_TAKEN),
    ]
    assert (actions[1].before, actions[1].after) == ("false", "true")
    assert shared[PATH].choices == {"/a": "user", "/b": "kit"}


def test_earlier_choices_apply_when_no_new_answer_is_given():
    previous = owning(SharedFile("json", False, (), {"/a": "kit"}))
    actions, shared = shared_actions([result(OLD, NEW, (Conflict("/a", 1, 2),))], previous, Choices())
    assert actions[1].note == KIT_TAKEN
    assert shared[PATH].choices == {"/a": "kit"}


def test_manual_file_shows_the_snippet_and_writes_nothing():
    actions, shared = shared_actions([result("{}", "{}", kind="manual", snippet="add x")], NONE, Choices())
    assert (actions[0].kind, actions[0].detail, actions[0].writes) == (MANUAL, "add x", False)
    assert shared[PATH].kind == "manual"


def test_deleted_file_leaves_the_manifest():
    actions, shared = shared_actions([result(OLD, None)], owning(SharedFile("json", True)), Choices())
    assert actions[0].kind == REMOVE
    assert shared == {}


def test_every_previous_shared_file_needs_a_result():
    with pytest.raises(ValueError, match="no merge result"):
        shared_actions([], owning(SharedFile("json", False)), Choices())


def test_created_paths_lists_files_this_run_creates():
    merges = [result(None, OLD, created=True), MergeResult("b.json", "json", OLD, NEW, (), ())]
    assert created_paths(merges) == frozenset({PATH})

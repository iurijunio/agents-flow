from agents_flow.install.merge.json_entries import apply_entries, missing_entries, remove_entry, remove_stale
from agents_flow.install.merge.prior import PriorState
from agents_flow.install.merge.result import Conflict, OwnedEntry

MODE = OwnedEntry("/permissions/defaultMode", "acceptEdits")
ALLOW = OwnedEntry("/permissions/allow", "Bash(git status *)", in_array=True)


def test_missing_entries_are_written_and_owned():
    document: dict = {}
    owned, conflicts = apply_entries(document, (MODE, ALLOW), PriorState())
    assert document == {"permissions": {"defaultMode": "acceptEdits", "allow": ["Bash(git status *)"]}}
    assert owned == (MODE, ALLOW)
    assert conflicts == ()


def test_equal_project_values_stay_the_projects():
    document = {"permissions": {"defaultMode": "acceptEdits", "allow": ["Bash(git status *)"]}}
    assert apply_entries(document, (MODE, ALLOW), PriorState()) == ((), ())
    assert apply_entries(document, (MODE, ALLOW), PriorState((MODE, ALLOW))) == ((MODE, ALLOW), ())


def test_a_different_value_is_a_conflict_kept_by_default():
    document = {"permissions": {"defaultMode": "plan"}}
    owned, conflicts = apply_entries(document, (MODE,), PriorState())
    assert document["permissions"]["defaultMode"] == "plan"
    assert owned == ()
    assert conflicts == (Conflict(MODE.pointer, "plan", "acceptEdits"),)


def test_the_kit_choice_takes_the_kit_value():
    document = {"permissions": {"defaultMode": "plan"}}
    prior = PriorState(choices={MODE.pointer: "kit"})
    owned, conflicts = apply_entries(document, (MODE,), prior)
    assert document["permissions"]["defaultMode"] == "acceptEdits"
    assert owned == (MODE,)
    assert len(conflicts) == 1


def test_a_kit_value_that_changed_is_updated_without_conflict():
    document = {"permissions": {"defaultMode": "default"}}
    prior = PriorState((OwnedEntry(MODE.pointer, "default"),))
    assert apply_entries(document, (MODE,), prior) == ((MODE,), ())
    assert document["permissions"]["defaultMode"] == "acceptEdits"


def test_stale_entries_go_and_project_items_stay():
    old = OwnedEntry("/permissions/allow", "Bash(old *)", in_array=True)
    document = {"permissions": {"allow": ["Bash(mine *)", "Bash(old *)"], "defaultMode": "x"}}
    remove_stale(document, PriorState((old, OwnedEntry(MODE.pointer, "x"))), (MODE,))
    assert document == {"permissions": {"allow": ["Bash(mine *)"], "defaultMode": "x"}}


def test_removal_drops_the_last_equal_item_and_empty_lists():
    document = {"a": [1, 2, 1], "b": [3]}
    remove_entry(document, OwnedEntry("/a", 1, in_array=True))
    remove_entry(document, OwnedEntry("/b", 3, in_array=True))
    assert document == {"a": [1, 2]}


def test_removal_keeps_a_key_the_user_changed():
    document = {"a": 2}
    remove_entry(document, OwnedEntry("/a", 1))
    assert document == {"a": 2}


def test_a_list_entry_over_another_type_is_a_conflict():
    entry = OwnedEntry("/a", 1, in_array=True)
    document = {"a": {}}
    assert apply_entries(document, (entry,), PriorState()) == ((), (Conflict("/a", {}, [1]),))
    assert apply_entries(document, (entry,), PriorState(choices={"/a": "kit"}))[0] == (entry,)
    assert document == {"a": [1]}


def test_missing_entries_are_listed():
    document = {"permissions": {"allow": ["Bash(git status *)"]}}
    assert missing_entries(document, (MODE, ALLOW)) == (MODE,)

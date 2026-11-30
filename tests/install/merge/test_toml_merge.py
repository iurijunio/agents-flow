import tomllib

import pytest

from agents_flow.install.merge.markers import Markers
from agents_flow.install.merge.prior import PriorState
from agents_flow.install.merge.result import MergeError, OwnedEntry
from agents_flow.install.merge.toml_merge import TomlMerge, merge_toml

MARKERS = Markers(".codex/config.toml", "# kit: begin", "# kit: end")
MODE = OwnedEntry("/sandbox_mode", "workspace-write")
NETWORK = OwnedEntry("/sandbox_workspace_write/network_access", False)
ENTRIES = (MODE, NETWORK)


def merge(before, entries=ENTRIES, prior=None):
    return merge_toml(TomlMerge(".codex/config.toml", before, entries, MARKERS, prior or PriorState()))


def test_new_file_holds_the_block():
    result = merge(None)
    assert result.after == (
        '# kit: begin\nsandbox_mode = "workspace-write"\n'
        "sandbox_workspace_write.network_access = false\n# kit: end\n"
    )
    assert result.entries == ENTRIES
    assert result.created


def test_a_declared_table_takes_the_kit_key_inside_it():
    before = '# mine\r\n[sandbox_workspace_write]\r\nwritable_roots = ["/tmp"]\r\n'
    result = merge(before)
    assert "[sandbox_workspace_write]\r\nnetwork_access = false  # agents-flow\r\n" in result.after
    assert tomllib.loads(result.after.replace("\r\n", "\n"))["sandbox_workspace_write"] == {
        "network_access": False,
        "writable_roots": ["/tmp"],
    }
    assert merge(result.after, prior=PriorState(result.entries)).after == result.after
    assert merge(result.after, (), PriorState(result.entries)).after == before


def test_a_project_value_is_a_conflict_and_the_kit_choice_replaces_it():
    before = 'sandbox_mode = "read-only"\n'
    kept = merge(before)
    assert tomllib.loads(kept.after)["sandbox_mode"] == "read-only"
    assert [conflict.user_value for conflict in kept.conflicts] == ["read-only"]
    taken = merge(before, prior=PriorState(choices={MODE.pointer: "kit"}))
    assert 'sandbox_mode = "workspace-write"  # agents-flow' in taken.after
    assert MODE in taken.entries


def test_a_value_the_kit_cannot_find_must_be_set_by_hand():
    before = "sandbox_workspace_write = { network_access = true }\n"
    with pytest.raises(MergeError, match="by hand"):
        merge(before, (NETWORK,), PriorState(choices={NETWORK.pointer: "kit"}))


def test_removal_deletes_a_created_file():
    created = merge(None)
    assert merge(created.after, (), PriorState(created.entries, created=True)).after is None


@pytest.mark.parametrize(
    ("before", "message"), [("model = \n", "config.toml"), ("# kit: begin\nx = 1\n", "expected one")]
)
def test_bad_files_are_errors(before, message):
    with pytest.raises(MergeError, match=message):
        merge(before)


def test_a_scalar_in_place_of_the_table_is_a_conflict():
    before = "sandbox_workspace_write = true\n"
    result = merge(before, (NETWORK,))
    assert result.after == before
    assert [c.pointer for c in result.conflicts] == ["/sandbox_workspace_write"]
    with pytest.raises(MergeError, match="by hand"):
        merge(before, (NETWORK,), PriorState(choices={"/sandbox_workspace_write": "kit"}))

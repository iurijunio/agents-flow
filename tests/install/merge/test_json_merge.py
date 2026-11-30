import json

import pytest

from agents_flow.install.merge.json_merge import JsonMerge, manual_missing, merge_json
from agents_flow.install.merge.prior import FIRST_INSTALL, PriorState
from agents_flow.install.merge.result import MergeError, OwnedEntry

ENABLED = OwnedEntry("/sandbox/enabled", True)
HOOK = OwnedEntry("/hooks/Stop", {"hooks": [{"type": "command", "command": "kit"}]}, in_array=True)


def merge(before, entries=(ENABLED,), prior=FIRST_INSTALL):
    return merge_json(JsonMerge("settings.json", before, entries, prior))


def test_format_is_kept_and_only_kit_keys_change():
    before = '{\r\n    "model": "opus",\r\n    "sandbox": {\r\n        "x": 1\r\n    }\r\n}'
    result = merge(before)
    assert result.after == (
        '{\r\n    "model": "opus",\r\n    "sandbox": {\r\n        "x": 1,\r\n'
        '        "enabled": true\r\n    }\r\n}'
    )
    assert result.kind == "json"
    assert not result.created


def test_an_unchanged_file_keeps_its_exact_text():
    before = '{"sandbox": {"enabled": true}}'
    assert merge(before).after == before


def test_a_new_file_is_created_with_two_spaces():
    result = merge(None)
    assert result.after == '{\n  "sandbox": {\n    "enabled": true\n  }\n}\n'
    assert result.created
    assert result.entries == (ENABLED,)


def test_a_conflict_keeps_the_user_value_and_reports_it():
    result = merge('{"sandbox": {"enabled": false}}\n')
    assert json.loads(result.after)["sandbox"]["enabled"] is False
    assert result.entries == ()
    assert [(c.pointer, c.user_value, c.kit_value) for c in result.conflicts] == [
        ("/sandbox/enabled", False, True)
    ]


def test_jsonc_is_manual_with_a_snippet():
    before = '{\n  // mine\n  "theme": "dark"\n}\n'
    result = merge_json(JsonMerge("opencode.json", before, (ENABLED, HOOK)))
    assert result.kind == "manual"
    assert result.after == before
    assert result.entries == (ENABLED, HOOK)
    assert json.loads(result.snippet) == {"sandbox": {"enabled": True}, "hooks": {"Stop": [HOOK.value]}}


def test_manual_missing_tracks_what_the_user_has_not_added():
    assert manual_missing('{\n  // mine\n  "theme": "dark"\n}\n', (ENABLED,)) == (ENABLED,)
    assert manual_missing('{"sandbox": {"enabled": true,}, // done\n}', (ENABLED,)) == ()


def test_removal_deletes_a_file_the_kit_created():
    created = merge(None)
    removed = merge(created.after, (), PriorState(created.entries, created=True))
    assert removed.after is None
    assert merge(None, ()).after is None


def test_removal_keeps_a_project_file_with_its_keys():
    installed = merge('{\n  "model": "opus"\n}\n')
    removed = merge(installed.after, (), PriorState(installed.entries))
    assert removed.after == '{\n  "model": "opus"\n}\n'


@pytest.mark.parametrize(("before", "message"), [("{bad", "settings.json"), ("[]", "JSON object")])
def test_bad_files_are_errors(before, message):
    with pytest.raises(MergeError, match=message):
        merge(before)


def test_arrange_places_items_and_owns_them():
    def arrange(document):
        document["list"] = ["kit", *document.get("list", [])]
        return (OwnedEntry("/list", "kit", in_array=True),)

    entry = OwnedEntry("/list", "kit", in_array=True)
    result = merge_json(JsonMerge("a.json", '{"list": ["mine"]}', (entry,), arrange=arrange))
    assert json.loads(result.after) == {"list": ["kit", "mine"]}
    assert result.entries == (entry,)


def test_a_value_of_another_type_on_the_path_is_a_conflict():
    kept = merge('{"sandbox": true}\n')
    assert kept.after == '{"sandbox": true}\n'
    assert [(c.pointer, c.user_value, c.kit_value) for c in kept.conflicts] == [
        ("/sandbox", True, {"enabled": True})
    ]
    taken = merge('{"sandbox": true}\n', prior=PriorState(choices={"/sandbox": "kit"}))
    assert json.loads(taken.after) == {"sandbox": {"enabled": True}}


def test_a_list_entry_over_another_type_is_a_conflict():
    result = merge('{"hooks": {"Stop": "x"}}', (HOOK,))
    assert [c.pointer for c in result.conflicts] == ["/hooks/Stop"]
    assert result.entries == ()


def test_removal_from_jsonc_tells_what_to_remove():
    before = '{\n  // mine\n  "sandbox": {"enabled": true}\n}\n'
    result = merge_json(JsonMerge("opencode.jsonc", before, (), PriorState((ENABLED,))))
    assert result.kind == "manual"
    assert result.after == before
    assert result.snippet.startswith("Remove these agents-flow entries by hand:\n")
    assert json.loads(result.snippet.split("\n", 1)[1]) == {"sandbox": {"enabled": True}}

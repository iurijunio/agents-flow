from agents_flow.install.merge.result import OwnedEntry
from agents_flow.install.tool_config.json_files import (
    command_group,
    hook_entries,
    key_entries,
    list_entries,
)


def test_command_group_adds_the_windows_override_only_when_given():
    assert command_group("a") == {"hooks": [{"type": "command", "command": "a"}]}
    assert command_group("a", "b")["hooks"][0]["commandWindows"] == "b"


def test_hook_entries_own_one_group_per_event():
    group = command_group("a")
    assert hook_entries(("Stop", "PreToolUse"), group) == (
        OwnedEntry("/hooks/Stop", group, in_array=True),
        OwnedEntry("/hooks/PreToolUse", group, in_array=True),
    )


def test_list_and_key_entries_escape_their_pointers():
    assert list_entries(["a/b"], [1]) == (OwnedEntry("/a~1b", 1, in_array=True),)
    assert key_entries(["sandbox"], {"enabled": True}) == (OwnedEntry("/sandbox/enabled", True),)

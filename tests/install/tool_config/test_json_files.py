from pathlib import PurePosixPath

import pytest

from agents_flow.install.tool_config.json_files import (
    ConfigFileError,
    added,
    command_group,
    json_file,
    list_field,
    merged_hooks,
    object_field,
    read_object,
)

FILE = PurePosixPath("cfg/settings.json")


def write(tmp_path, text):
    path = tmp_path / FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_missing_file_reads_as_empty(tmp_path):
    assert read_object(tmp_path, FILE) == {}


def test_reads_an_object_with_a_bom(tmp_path):
    write(tmp_path, '﻿{"a": 1}')
    assert read_object(tmp_path, FILE) == {"a": 1}


@pytest.mark.parametrize(("text", "message"), [("{bad", "cfg/settings.json"), ("[1]", "JSON object")])
def test_bad_files_are_errors(tmp_path, text, message):
    write(tmp_path, text)
    with pytest.raises(ConfigFileError, match=message):
        read_object(tmp_path, FILE)


def test_read_stays_inside_the_target(tmp_path):
    with pytest.raises(ValueError, match="outside"):
        read_object(tmp_path, PurePosixPath("../x.json"))


def test_field_types_are_checked():
    with pytest.raises(ConfigFileError, match="'hooks' must be an object"):
        object_field({"hooks": []}, "hooks", FILE)
    with pytest.raises(ConfigFileError, match="'ask' must be a list"):
        list_field({"ask": "x"}, "ask", FILE)
    assert object_field({}, "hooks", FILE) == {}
    assert list_field({}, "ask", FILE) == []


def test_json_file_is_indented_with_a_final_new_line():
    assert json_file(FILE, {"a": "é"}).content == '{\n  "a": "é"\n}\n'


def test_added_keeps_order_and_skips_present_items():
    assert added(["b", "a"], ["a", "c"]) == ["b", "a", "c"]


def test_merged_hooks_replaces_only_kit_groups():
    other = {"matcher": "Bash", "hooks": [{"type": "command", "command": "lint.sh"}]}
    old_kit = command_group("python old/run.py x")
    existing = {"PreToolUse": [other, old_kit], "Notification": [other]}
    merged = merged_hooks(existing, ("PreToolUse", "Stop"), command_group("python new/run.py x"), "run.py")
    assert merged["PreToolUse"] == [other, command_group("python new/run.py x")]
    assert merged["Stop"] == [command_group("python new/run.py x")]
    assert merged["Notification"] == [other]


def test_command_group_adds_the_windows_override_only_when_given():
    assert command_group("a") == {"hooks": [{"type": "command", "command": "a"}]}
    assert command_group("a", "b")["hooks"][0]["commandWindows"] == "b"


def test_merged_hooks_rejects_a_bad_event_value():
    with pytest.raises(ConfigFileError, match=r"hooks\.Stop"):
        merged_hooks({"Stop": {}}, ("Stop",), "cmd", "run.py")

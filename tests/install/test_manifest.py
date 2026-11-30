import json
import sys
from pathlib import Path

import pytest

from agents_flow.config.paths import machine_path, manifest_path
from agents_flow.install.manifest import (
    Install,
    KitVersion,
    Machine,
    Manifest,
    ManifestError,
    SharedFile,
    clear_pending,
    current_machine,
    machine_text,
    manifest_text,
    parse_machine,
    parse_manifest,
    pending_path,
    read_machine,
    read_manifest,
    read_pending,
    sha256_text,
    write_pending,
)
from agents_flow.install.merge.result import OwnedEntry


def sample() -> Manifest:
    shared = SharedFile(
        "json",
        True,
        (OwnedEntry("/hooks/Stop", {"command": "x"}, True), OwnedEntry("/sandbox/enabled", True)),
        {"/sandbox/enabled": "user"},
    )
    install = Install(
        KitVersion("0.1.0", "abc", True), ("claude", "codex"), "python3", ("test:make test",), "def456", "kit"
    )
    return Manifest(install, {".claude/agents/a.md": sha256_text("a")}, {".claude/settings.json": shared})


def test_manifest_round_trip_keeps_every_field():
    assert parse_manifest(manifest_text(sample())) == sample()


def test_manifest_text_is_sorted_json_with_format_version():
    data = json.loads(manifest_text(sample()))
    assert data["format_version"] == 1
    assert list(data) == sorted(data)
    entries = data["shared"][".claude/settings.json"]["entries"]
    assert entries == [
        {"pointer": "/hooks/Stop", "value": {"command": "x"}, "in_array": True},
        {"pointer": "/sandbox/enabled", "value": True},
    ]


def test_manifest_without_declined_reads_as_empty():
    data = json.loads(manifest_text(sample()))
    del data["declined"]
    assert parse_manifest(json.dumps(data)).install.declined == ()


def test_read_manifest_is_none_without_install(tmp_path: Path):
    assert read_manifest(tmp_path) is None


def test_read_manifest_reads_the_project_file(tmp_path: Path):
    manifest_path(tmp_path).parent.mkdir(parents=True)
    manifest_path(tmp_path).write_text(manifest_text(sample()), encoding="utf-8")
    assert read_manifest(tmp_path) == sample()


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"format_version": 2}, "newer than this kit"),
        ({"format_version": True}, "bad format_version"),
        ({"tools": ["claude", 1]}, "must be a string"),
        ({"files": {"a": 1}}, "must be a string"),
        ({"shared": {"a": {"kind": "yaml"}}}, "unknown kind"),
    ],
)
def test_parse_manifest_rejects_bad_values(change: dict, message: str):
    data = json.loads(manifest_text(sample())) | change
    with pytest.raises(ManifestError, match=message):
        parse_manifest(json.dumps(data))


def test_parse_manifest_rejects_a_bad_choice():
    data = json.loads(manifest_text(sample()))
    data["shared"][".claude/settings.json"]["choices"] = {"/x": "maybe"}
    with pytest.raises(ManifestError, match="bad choice"):
        parse_manifest(json.dumps(data))


def test_parse_manifest_rejects_text_that_is_not_an_object():
    with pytest.raises(ManifestError, match="not valid JSON"):
        parse_manifest("{")
    with pytest.raises(ManifestError, match="not a JSON object"):
        parse_manifest("[]")


def test_pending_record_joins_runs_and_clears(tmp_path: Path):
    assert read_pending(tmp_path) == frozenset()
    write_pending(tmp_path, frozenset({"a.json"}))
    write_pending(tmp_path, frozenset({"b.json"}))
    assert read_pending(tmp_path) == frozenset({"a.json", "b.json"})
    assert json.loads(pending_path(tmp_path).read_text(encoding="utf-8"))["format_version"] == 1
    clear_pending(tmp_path)
    assert read_pending(tmp_path) == frozenset()


def test_machine_round_trip_and_read(tmp_path: Path):
    machine = Machine("/usr/bin/python3", "/work/project")
    assert parse_machine(machine_text(machine)) == machine
    assert read_machine(tmp_path) is None
    machine_path(tmp_path).parent.mkdir(parents=True)
    machine_path(tmp_path).write_text(machine_text(machine), encoding="utf-8")
    assert read_machine(tmp_path) == machine


def test_current_machine_finds_the_interpreter(tmp_path: Path):
    machine = current_machine(tmp_path, sys.executable)
    assert Path(machine.python_path) == Path(sys.executable).resolve()
    assert Path(machine.python_path).is_file()
    assert machine.project_root == str(tmp_path.resolve())


def test_current_machine_rejects_an_unknown_command(tmp_path: Path):
    with pytest.raises(ManifestError, match="not found"):
        current_machine(tmp_path, "no-such-python-xyz")


def test_manifest_without_quality_keys_reads_as_unset():
    data = json.loads(manifest_text(sample()))
    del data["quality_baseline"], data["pre_commit"]
    install = parse_manifest(json.dumps(data)).install
    assert (install.quality_baseline, install.pre_commit) == (None, "")


def test_unset_baseline_and_no_hook_write_empty_baseline_and_no_pre_commit_key():
    manifest = Manifest(Install(KitVersion("0.1.0", "abc"), ("claude",), "python3"))
    data = json.loads(manifest_text(manifest))
    assert data["quality_baseline"] == ""
    assert "pre_commit" not in data


def test_unknown_pre_commit_mode_is_an_error():
    data = json.loads(manifest_text(sample()))
    data["pre_commit"] = "sometimes"
    with pytest.raises(ManifestError, match="pre_commit"):
        parse_manifest(json.dumps(data))

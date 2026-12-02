import json
from pathlib import Path

from agents_flow.install.opencode_cleanup import (
    Cleanup,
    find_cleanup,
    global_folder,
    project_cleanup,
    read_object,
)

GLOBAL = {"model": "go/haiku", "provider": {"router": {"options": {"apiKey": "sk-1"}}}}


def test_global_folder_prefers_xdg(tmp_path: Path):
    assert global_folder({"XDG_CONFIG_HOME": "/x"}, tmp_path) == Path("/x/opencode")
    assert global_folder({}, tmp_path) == tmp_path / ".config" / "opencode"


def test_duplicates_of_the_global_config_are_offered():
    project = {"model": "go/haiku", "provider": {"router": {}, "mine": {}}, "theme": "dark"}
    assert find_cleanup(project, GLOBAL).pointers == ("/provider/router", "/model")


def test_a_project_only_provider_or_model_is_never_offered():
    project = {"model": "other/model", "provider": {"mine": {}}}
    assert find_cleanup(project, GLOBAL) == Cleanup()


def test_inline_keys_are_reported_but_env_references_are_not():
    project = {
        "provider": {"a": {"options": {"apiKey": "sk-2"}}, "b": {"options": {"apiKey": "{env:B_KEY}"}}}
    }
    assert find_cleanup(project, {}).inline_keys == ("a",)


def test_unreadable_or_missing_configs_offer_nothing():
    assert read_object(None) == {}
    assert read_object("{not json") == {}
    assert read_object("[1]") == {}


def test_project_cleanup_reads_the_global_jsonc(tmp_path: Path):
    folder = tmp_path / "opencode"
    folder.mkdir()
    (folder / "opencode.jsonc").write_text('{\n  // mine\n  "model": "go/haiku",\n}\n', encoding="utf-8")
    found = project_cleanup(json.dumps({"model": "go/haiku"}), {"XDG_CONFIG_HOME": str(tmp_path)})
    assert found.pointers == ("/model",)

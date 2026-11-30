from pathlib import Path

import pytest

from agents_flow.config.paths import MANIFEST_FILE, config_path
from agents_flow.install.manifest import ManifestError
from agents_flow.install.merge.json_merge import JsonMerge, merge_json
from agents_flow.install.merge.result import OwnedEntry
from agents_flow.install.plan.actions import CONFLICT, REMOVE
from agents_flow.install.plan.apply import apply_plan
from agents_flow.install.plan.build import PlanInput, build_plan
from agents_flow.install.plan.choices import Choices, Previous, merge_prior, read_previous
from agents_flow.install.plan.uninstall import build_uninstall_plan
from tests.install.plan.files import put, read

AGENT = ".claude/agents/reviewer.md"
EDITED = ".claude/agents/planner.md"
SETTINGS = ".claude/settings.json"
ENTRY = OwnedEntry("/sandbox/enabled", True)


def settings_merge(root: Path, entries: tuple[OwnedEntry, ...]):
    before = (root / SETTINGS).read_text(encoding="utf-8") if (root / SETTINGS).is_file() else None
    return merge_json(
        JsonMerge(SETTINGS, before, entries, merge_prior(read_previous(root), SETTINGS, Choices()))
    )


@pytest.fixture
def installed(tmp_path: Path, install, machine) -> Path:
    put(tmp_path, "docs/product.md", "product\n")
    put(tmp_path, config_path(tmp_path).relative_to(tmp_path).as_posix(), "[tiers]\n")
    put(tmp_path, SETTINGS, '{"model": "x"}\n')
    files = {AGENT: "kit\n", EDITED: "kit\n", ".agents-flow/runtime/hook.py": "pass\n"}
    merges = (settings_merge(tmp_path, (ENTRY,)),)
    plan = build_plan(PlanInput(tmp_path, install, files, merges, machine, read_previous(tmp_path)))
    apply_plan(tmp_path, plan)
    put(tmp_path, ".agents-flow/runtime/__pycache__/hook.pyc", "\x00")
    put(tmp_path, ".agents-flow/state/session.json", "{}")
    put(tmp_path, EDITED, "my planner\n")
    return tmp_path


def test_uninstall_removes_kit_files_entries_and_folders(installed: Path):
    plan = build_uninstall_plan(installed, read_previous(installed), (settings_merge(installed, ()),))
    assert plan.actions[-1] == plan.of_kind(REMOVE)[-1]
    assert plan.actions[-1].path == MANIFEST_FILE.as_posix()
    (conflict,) = plan.of_kind(CONFLICT)
    assert conflict.path == EDITED
    apply_plan(installed, plan)
    assert not (installed / AGENT).exists()
    assert read(installed, EDITED) == "my planner\n"
    assert read(installed, SETTINGS) == '{"model": "x"}\n'
    assert sorted(path.name for path in (installed / ".agents-flow").iterdir()) == ["config.toml"]
    assert read(installed, "docs/product.md") == "product\n"


def test_uninstall_removes_an_edited_file_on_choice(installed: Path):
    plan = build_uninstall_plan(
        installed, read_previous(installed), (settings_merge(installed, ()),), {EDITED: "kit"}
    )
    assert not plan.of_kind(CONFLICT)
    apply_plan(installed, plan)
    assert not (installed / EDITED).exists()


def test_uninstall_needs_a_manifest(tmp_path: Path):
    with pytest.raises(ManifestError, match="not installed"):
        build_uninstall_plan(tmp_path, Previous(), ())

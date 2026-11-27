from pathlib import Path

from agents_flow.hooks.context.phase_hint import (
    EXISTING_CODE_HINT,
    NEW_PROJECT_HINT,
    has_code,
    inject_phase_hint,
)
from agents_flow.hooks.events import Action, EventKind
from tests.hooks.hook_context import make_context, make_event


def touch(root: Path, name: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x", encoding="utf-8")


def start(root: Path):
    return inject_phase_hint(make_event(EventKind.SESSION_START, root), make_context(root))


def test_new_project_starts_with_brainstorm(tmp_path: Path) -> None:
    for name in ("AGENTS.md", "docs/work/1-a.md", "docs/notes.txt", ".claude/settings.json", ".gitignore"):
        touch(tmp_path, name)
    decision = start(tmp_path)
    assert decision.action is Action.INJECT
    assert decision.text == NEW_PROJECT_HINT
    assert "brainstorm" in decision.text


def test_fresh_dev_install_target_starts_with_brainstorm(tmp_path: Path) -> None:
    for name in (
        ".agents-flow/runtime/run.py",
        ".opencode/plugins/agents-flow/index.ts",
        ".gitignore",
        ".gitattributes",
        "opencode.json",
        "AGENTS.md",
        "CLAUDE.md",
    ):
        touch(tmp_path, name)
    assert start(tmp_path).text == NEW_PROJECT_HINT


def test_kit_file_name_below_the_root_is_code(tmp_path: Path) -> None:
    touch(tmp_path, "app/opencode.json")
    assert has_code(tmp_path)


def test_existing_code_runs_discovery(tmp_path: Path) -> None:
    touch(tmp_path, "src/app.py")
    assert start(tmp_path).text == EXISTING_CODE_HINT
    assert "discovery" in EXISTING_CODE_HINT


def test_product_doc_gives_no_hint(tmp_path: Path) -> None:
    touch(tmp_path, "docs/product.md")
    touch(tmp_path, "src/app.py")
    assert start(tmp_path).action is Action.ALLOW


def test_docs_only_counts_at_the_root(tmp_path: Path) -> None:
    touch(tmp_path, "pkg/docs/conf.py")
    assert has_code(tmp_path)


def test_empty_project_has_no_code(tmp_path: Path) -> None:
    assert not has_code(tmp_path)

from pathlib import Path

from agents_flow.hooks.checks.work_file_check import check_work_file
from agents_flow.hooks.events import Action, ToolCall, ToolKind
from tests.hooks.context.work_text import D3_WORK, write_work
from tests.hooks.hook_context import make_context, post_tool

BROKEN = D3_WORK.replace("  Scenario: Works\n", "").replace("- [x] T1", "- [?] T1")


def edit(context, root: Path, *paths: str, deleted: tuple[str, ...] = ()):
    call = ToolCall(kind=ToolKind.EDIT, name="Edit", paths=paths, deleted=deleted)
    return check_work_file(post_tool(root, call), context)


def test_broken_work_file_is_rejected_once_with_each_fault(tmp_path: Path) -> None:
    write_work(tmp_path, "1-a.md", BROKEN)
    context = make_context(tmp_path)
    first = edit(context, tmp_path, "docs/work/1-a.md")
    assert first.action is Action.BLOCK
    assert first.text.splitlines()[1:] == [
        "- docs/work/1-a.md: The spec has no Gherkin `Scenario:`.",
        "- docs/work/1-a.md: Bad task marker (use `- [ ] T<n>`, `- [x] T<n>`, `- [!] T<n>`):"
        " - [?] T1 - Done task.",
    ]
    assert edit(context, tmp_path, "docs/work/1-a.md").action is Action.ALLOW


def test_valid_work_file_passes_with_no_text(tmp_path: Path) -> None:
    write_work(tmp_path, "1-a.md", D3_WORK)
    decision = edit(make_context(tmp_path), tmp_path, str(tmp_path / "docs" / "work" / "1-a.md"))
    assert decision.action is Action.ALLOW
    assert decision.text == ""


def test_other_files_and_deletes_are_skipped(tmp_path: Path) -> None:
    write_work(tmp_path, "1-a.md", BROKEN)
    (tmp_path / "notes.md").write_text(BROKEN, encoding="utf-8")
    context = make_context(tmp_path)
    assert edit(context, tmp_path, "notes.md").action is Action.ALLOW
    assert edit(context, tmp_path, "docs/work/1-a.md", deleted=("docs/work/1-a.md",)).action is Action.ALLOW

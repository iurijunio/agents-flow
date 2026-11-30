from agents_flow.install.merge.gitignore import merge_gitignore
from agents_flow.install.merge.prior import PriorState

LINES = (".agents-flow/state/", ".codex/hooks.json")


def test_block_is_appended_after_the_project_lines():
    result = merge_gitignore("node_modules/\n", LINES)
    assert result.after == (
        "node_modules/\n\n# agents-flow:begin\n.agents-flow/state/\n.codex/hooks.json\n# agents-flow:end\n"
    )


def test_update_and_removal():
    installed = merge_gitignore("node_modules/\n", LINES).after
    updated = merge_gitignore(installed, LINES[:1]).after
    assert ".codex/hooks.json" not in updated
    assert merge_gitignore(updated, ()).after == "node_modules/\n"
    created = merge_gitignore(None, LINES)
    assert merge_gitignore(created.after, (), PriorState(created=True)).after is None

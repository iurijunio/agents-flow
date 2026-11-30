"""What an install collects: kit files and merges, removals for dropped tools."""

import sys
from pathlib import Path

from agents_flow.config.model import Config
from agents_flow.install.commands.gather import CODEX_HOOKS, STATE_LINE, KitRequest, gather, gitignore_lines
from agents_flow.install.kit_permissions import KitPermissions, kit_permissions
from agents_flow.install.manifest import Install, KitVersion, Manifest, SharedFile
from agents_flow.install.merge.result import OwnedEntry
from agents_flow.install.plan.choices import Choices, Previous


def request(kit: Path, target: Path, tools: tuple[str, ...], ignored: bool = False) -> KitRequest:
    permissions = kit_permissions(KitPermissions(kit, Config(), tools, sys.executable))
    return KitRequest(kit, target, tools, sys.executable, Config(), permissions, codex_hooks_ignored=ignored)


def test_gather_lists_kit_files_and_merges(kit: Path, tmp_path: Path) -> None:
    gathered = gather(request(kit, tmp_path, ("claude",)), Previous(), Choices())
    assert ".claude/agents/builder.md" in gathered.files
    assert ".agents-flow/runtime/run.py" in gathered.files
    paths = {merge.path for merge in gathered.merges}
    assert {".claude/settings.json", "AGENTS.md", "CLAUDE.md", ".gitignore"} <= paths


def test_dropped_tool_is_merged_for_removal(kit: Path, tmp_path: Path) -> None:
    owned = SharedFile("json", True, (OwnedEntry("/permissions", {"action": "shell"}, True),))
    manifest = Manifest(
        Install(KitVersion("0", "c"), ("claude", "opencode"), "python"), {}, {"opencode.json": owned}
    )
    gathered = gather(request(kit, tmp_path, ("claude",)), Previous(manifest), Choices())
    assert "opencode.json" in {merge.path for merge in gathered.merges}
    assert not any(path.startswith(".opencode/") for path in gathered.files)


def test_gitignore_lines(kit: Path, tmp_path: Path) -> None:
    assert gitignore_lines(request(kit, tmp_path, ("codex",))) == (STATE_LINE,)
    assert gitignore_lines(request(kit, tmp_path, ("codex",), ignored=True)) == (STATE_LINE, CODEX_HOOKS)

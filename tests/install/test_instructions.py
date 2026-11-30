from pathlib import Path

import pytest

from agents_flow.install.instructions import (
    CLAUDE_POINTER,
    InstructionsError,
    InstructionsMerge,
    claude_move_offer,
    instruction_files,
    instruction_merges,
    skip_notice,
)
from agents_flow.install.merge.agents_md import MARKERS
from agents_flow.install.merge.prior import PriorState
from agents_flow.install.writer import write_files
from tests.conftest import FIXTURE_KIT


def test_empty_target_gets_kit_agents_and_claude_pointer(tmp_path: Path):
    write_files(tmp_path, instruction_files(FIXTURE_KIT, tmp_path))
    kit_text = (FIXTURE_KIT / "AGENTS.md").read_bytes().replace(b"\r\n", b"\n")
    assert (tmp_path / "AGENTS.md").read_bytes() == kit_text
    assert (tmp_path / "CLAUDE.md").read_text(encoding="utf-8") == CLAUDE_POINTER == "@AGENTS.md\n"
    assert skip_notice(tmp_path) is not None


def test_empty_target_has_no_skip_notice(tmp_path: Path):
    assert skip_notice(tmp_path) is None


@pytest.mark.parametrize("existing", ["AGENTS.md", "CLAUDE.md"])
def test_target_with_either_file_gets_nothing(tmp_path: Path, existing: str):
    (tmp_path / existing).write_text("mine", encoding="utf-8")
    assert instruction_files(FIXTURE_KIT, tmp_path) == []
    assert skip_notice(tmp_path) == f"Skipped AGENTS.md and CLAUDE.md: the target already has {existing}"


def test_missing_kit_agents_is_an_error(tmp_path: Path):
    with pytest.raises(InstructionsError, match=r"AGENTS\.md"):
        instruction_files(tmp_path / "kit", tmp_path)


KIT_TEXT = "# Kit\n\nKit rule.\n"


def test_existing_agents_md_keeps_its_rules_below_the_block(tmp_path: Path):
    (tmp_path / "AGENTS.md").write_bytes(b"# Project\n\n- Rule.\n")
    agents, claude = instruction_merges(InstructionsMerge(tmp_path, KIT_TEXT))
    assert agents.after.startswith(f"{MARKERS.begin}\n# Kit")
    assert agents.after.endswith(f"{MARKERS.end}\n\n# Project\n\n- Rule.\n")
    assert claude.after == CLAUDE_POINTER
    assert claude.created


def test_claude_md_only_moves_its_content_when_accepted(tmp_path: Path):
    (tmp_path / "CLAUDE.md").write_bytes(b"Old rules.\n")
    assert claude_move_offer(tmp_path) == "Old rules.\n"
    agents, claude = instruction_merges(InstructionsMerge(tmp_path, KIT_TEXT, move=True))
    assert agents.after.endswith(f"{MARKERS.end}\n\nOld rules.\n")
    assert agents.created
    assert claude.after == CLAUDE_POINTER


def test_claude_md_only_without_the_move_gets_the_pointer_on_top(tmp_path: Path):
    (tmp_path / "CLAUDE.md").write_bytes(b"Old rules.\n")
    agents, claude = instruction_merges(InstructionsMerge(tmp_path, KIT_TEXT))
    assert "Old rules." not in agents.after
    assert claude.after == "@AGENTS.md\nOld rules.\n"


def test_uninstall_removes_the_block_and_the_pointer(tmp_path: Path):
    (tmp_path / "AGENTS.md").write_bytes(b"# Project\n")
    (tmp_path / "CLAUDE.md").write_bytes(b"Mine.\n")
    agents, claude = instruction_merges(InstructionsMerge(tmp_path, KIT_TEXT))
    (tmp_path / "AGENTS.md").write_bytes(agents.after.encode())
    (tmp_path / "CLAUDE.md").write_bytes(claude.after.encode())
    priors = InstructionsMerge(tmp_path, "", PriorState(agents.entries), PriorState(claude.entries))
    removed_agents, removed_claude = instruction_merges(priors)
    assert removed_agents.after == "# Project\n"
    assert removed_claude.after == "Mine.\n"

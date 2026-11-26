from pathlib import Path

import pytest

from agents_flow.install.instructions import (
    CLAUDE_POINTER,
    InstructionsError,
    instruction_files,
    skip_notice,
)
from agents_flow.install.writer import write_files
from tests.conftest import FIXTURE_KIT


def test_empty_target_gets_kit_agents_and_claude_pointer(tmp_path: Path):
    write_files(tmp_path, instruction_files(FIXTURE_KIT, tmp_path))
    assert (tmp_path / "AGENTS.md").read_bytes() == (FIXTURE_KIT / "AGENTS.md").read_bytes()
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

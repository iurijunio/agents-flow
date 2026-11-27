from pathlib import Path

import pytest

from agents_flow.skill_scripts import repo_map
from agents_flow.skill_scripts.common.script_io import EXIT_USAGE, LINE_CAP
from tests.skill_scripts.repo.sample_repo import write_sample_repo


def map_output(root: Path, capsys: pytest.CaptureFixture[str]) -> list[str]:
    assert repo_map.main([], root) == 0
    return capsys.readouterr().out.splitlines()


def test_repo_map_prints_facts_with_file_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    lines = map_output(write_sample_repo(tmp_path), capsys)
    assert len(lines) <= LINE_CAP
    assert "- python >=3.13 — pyproject.toml:3" in lines
    assert "- test: make test — Makefile:4" in lines
    assert "- lint: ruff check . — .github/workflows/ci.yml:11" in lines
    assert "Top folders: src/, tests/" in lines
    assert "- AGENTS.md:1" in lines
    assert "- src/app/db/migrations/" in lines


def test_repo_map_proposes_config(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    lines = map_output(write_sample_repo(tmp_path), capsys)
    start = lines.index("Proposal for .agents-flow/config.toml (ask the user before writing it):")
    proposal = lines[start + 1 :]
    assert proposal[0].startswith("test_patterns = [") and "make test" in proposal[0]
    assert proposal[1:] == ["[format]", 'py = "ruff format {path}"', "[lint]", 'py = "ruff check {path}"']


def test_repo_map_is_deterministic_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_sample_repo(tmp_path)
    before = sorted(path.as_posix() for path in root.rglob("*"))
    assert map_output(root, capsys) == map_output(root, capsys)
    assert sorted(path.as_posix() for path in root.rglob("*")) == before


def test_empty_repo(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    lines = map_output(tmp_path, capsys)
    assert lines == [
        "Stack: none",
        "Commands: none",
        "Top folders: none",
        "Rule files: none",
        "Migration folders: none",
    ]


def test_usage(tmp_path: Path) -> None:
    assert repo_map.main(["--help"], tmp_path) == 0
    assert repo_map.main(["extra"], tmp_path) == EXIT_USAGE

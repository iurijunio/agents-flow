import re

from agents_flow.config.model import DEFAULT_TEST_PATTERNS
from agents_flow.skill_scripts.repo import proposal
from agents_flow.skill_scripts.repo.facts import Command


def command(kind: str, text: str) -> Command:
    return Command(kind, text, "Makefile", 1)


def test_patterns_keep_defaults_and_add_uncovered() -> None:
    patterns = proposal.test_patterns([command("test", "pytest -q"), command("test", "make test")])
    assert patterns[: len(DEFAULT_TEST_PATTERNS)] == list(DEFAULT_TEST_PATTERNS)
    assert len(patterns) == len(DEFAULT_TEST_PATTERNS) + 1
    assert re.search(patterns[-1], "make test")


def test_no_patterns_when_defaults_cover_all() -> None:
    assert proposal.test_patterns([command("test", "pytest")]) == []


def test_file_commands_by_extension() -> None:
    found = [command("lint", "npx eslint ."), command("format", "ruff format --check .")]
    assert proposal.file_commands(found, "lint") == {ext: "npx eslint {path}" for ext in ("js", "ts", "tsx")}
    assert proposal.file_commands(found, "format") == {"py": "ruff format {path}"}


def test_proposal_lines_are_toml() -> None:
    lines = proposal.proposal_lines([command("lint", "ruff check .")])
    assert lines == ["[lint]", 'py = "ruff check {path}"']
    assert proposal.proposal_lines([]) == []

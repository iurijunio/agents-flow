from pathlib import Path

from agents_flow.skill_scripts.repo import commands
from agents_flow.skill_scripts.repo.facts import Command
from tests.skill_scripts.repo.sample_repo import PACKAGE, write_sample_repo
from tests.skill_scripts.sample_docs import write_doc


def test_commands_from_makefile_ci_and_tools(tmp_path: Path) -> None:
    found = commands.repo_commands(write_sample_repo(tmp_path))
    assert found == [
        Command("test", "make test", ".github/workflows/ci.yml", 8),
        Command("test", "make test", "Makefile", 4),
        Command("lint", "ruff check .", ".github/workflows/ci.yml", 11),
        Command("lint", "make lint", "Makefile", 1),
        Command("lint", "ruff check .", "pyproject.toml", 8),
        Command("format", "ruff format --check .", ".github/workflows/ci.yml", 10),
        Command("format", "ruff format .", "pyproject.toml", 8),
    ]


def test_package_scripts(tmp_path: Path) -> None:
    write_doc(tmp_path, "package.json", PACKAGE)
    assert commands.repo_commands(tmp_path) == [
        Command("test", "npm test", "package.json", 6),
        Command("build", "npm run build", "package.json", 7),
    ]


def test_ci_line_command_skips_other_keys() -> None:
    assert commands.ci_line_command("      - name: Run pytest") is None
    assert commands.ci_line_command("      - run: pytest -q") == "pytest -q"
    assert commands.ci_line_command("    - npm test") == "npm test"
    assert commands.ci_line_command("        run: |") is None


def test_command_kind() -> None:
    assert commands.command_kind("ruff format --check .") == "format"
    assert commands.command_kind("go test ./...") == "test"
    assert commands.command_kind("echo hi") is None

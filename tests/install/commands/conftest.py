"""Installer command fixtures: a committed git project, a scripted prompter, a run helper."""

import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from agents_flow.install.commands.install_run import run_install
from agents_flow.install.commands.options import RunOptions
from agents_flow.install.commands.status import run_status
from agents_flow.install.commands.uninstall import run_uninstall

GIT_USER = ("-c", "user.email=test@example.com", "-c", "user.name=test", "-c", "core.autocrlf=false")


def git(folder: Path, *args: str) -> str:
    """Run git in the folder and return its output."""
    done = subprocess.run(["git", *GIT_USER, *args], cwd=folder, capture_output=True, text=True, check=True)
    return done.stdout


def commit_all(folder: Path) -> None:
    """Stage and commit every file."""
    git(folder, "add", "-A")
    git(folder, "commit", "-qm", "snapshot", "--allow-empty")


@dataclass
class ScriptedPrompter:
    """Answers questions that contain a key; any other question gets its default."""

    answers: dict[str, object] = field(default_factory=dict)
    asked: list[str] = field(default_factory=list)

    def answer(self, question: str, default: object) -> object:
        self.asked.append(question)
        return next((value for key, value in self.answers.items() if key in question), default)

    def confirm(self, question: str, default: bool) -> bool:
        return bool(self.answer(question, default))

    def text(self, question: str, default: str) -> str:
        return str(self.answer(question, default))


@dataclass
class Runner:
    """Runs installer commands against one project and keeps the printed lines."""

    kit: Path
    project: Path
    lines: list[str] = field(default_factory=list)

    def options(self, *flags: str, tools: tuple[str, ...] | None = ("claude",)) -> RunOptions:
        return RunOptions(
            self.kit,
            self.project,
            tools,
            sys.executable,
            "--dry-run" in flags,
            "--yes" in flags,
            "--force" in flags,
        )

    def install(self, *flags: str, prompter: ScriptedPrompter | None = None, **kwargs: object) -> int:
        self.lines.clear()
        options = self.options(*flags, **kwargs)
        return run_install(options, prompter or ScriptedPrompter(), self.lines.append, lambda _name: None)

    def uninstall(self, *flags: str, prompter: ScriptedPrompter | None = None) -> int:
        self.lines.clear()
        return run_uninstall(self.options(*flags), prompter or ScriptedPrompter(), self.lines.append)

    def status(self) -> int:
        self.lines.clear()
        return run_status(self.options(), self.lines.append)

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A committed git project with project rules in AGENTS.md and a .claude folder."""
    folder = tmp_path / "app"
    folder.mkdir()
    git(folder, "init", "-q")
    (folder / "AGENTS.md").write_text("# App rules\n- Use tabs.\n", encoding="utf-8", newline="\n")
    (folder / ".claude").mkdir()
    (folder / ".claude" / "keep.txt").write_text("x\n", encoding="utf-8")
    commit_all(folder)
    return folder


@pytest.fixture
def runner(kit: Path, project: Path) -> Runner:
    """A runner over the fixture kit and the project."""
    return Runner(kit, project)

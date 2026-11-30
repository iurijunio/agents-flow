"""Quality gate test helpers: code text builders and a temporary git project with a manifest."""

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

from agents_flow.config.paths import manifest_path
from agents_flow.formats.manifest_view import FILES_KEY, QUALITY_BASELINE_KEY


def function_text(name: str, lines: int, params: int = 0) -> str:
    """A Python function of exactly `lines` lines with `params` parameters."""
    args = ", ".join(f"arg{index}" for index in range(params))
    body = [f"    value = {index}" for index in range(lines - 2)]
    return "\n".join([f"def {name}({args}):", *body, "    return value"]) + "\n"


def git(root: Path, *args: str) -> str:
    """Run git in `root` and return its stdout."""
    done = subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)
    return done.stdout.strip()


@dataclass
class Project:
    """A temporary git project: write files, commit them, record the quality baseline."""

    root: Path

    def write(self, path: str, text: str) -> None:
        full = self.root / path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(text, encoding="utf-8", newline="\n")

    def commit(self, message: str = "change") -> str:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", message)
        return git(self.root, "rev-parse", "HEAD")

    def set_baseline(self, commit: str, kit_files: tuple[str, ...] = ()) -> None:
        data = {QUALITY_BASELINE_KEY: commit, FILES_KEY: {path: "x" for path in kit_files}}
        target = manifest_path(self.root)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data), encoding="utf-8")


def init_project(root: Path) -> Project:
    """An initialized git repository without commits."""
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "test")
    git(root, "config", "core.autocrlf", "false")
    return Project(root)

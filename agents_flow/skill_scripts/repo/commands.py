"""Test, lint, format and build commands from the Makefile, package.json, CI files and tool configs."""

import re
from pathlib import Path

from agents_flow.skill_scripts.repo.facts import Command
from agents_flow.skill_scripts.repo.file_scan import files_like, line_matches, numbered_lines

KINDS = ("test", "lint", "format", "build")
MAKE_TARGETS = {"test": "test", "tests": "test", "lint": "lint", "check": "lint"}
MAKE_TARGETS |= {"fmt": "format", "format": "format", "build": "build"}
MAKE_TARGET = re.compile(r"^([A-Za-z][\w-]*)\s*:(?!=)")
PACKAGE_SCRIPT = re.compile(r'^\s*"(test|lint|format|fmt|build)"\s*:\s*"[^"]*"')
CI_GLOBS = (".github/workflows/*.yml", ".github/workflows/*.yaml", ".gitlab-ci.yml", "azure-pipelines.yml")
YAML_KEY = re.compile(r"^[\w.-]+\s*:")
COMMAND_KINDS = (
    ("format", re.compile(r"\b(ruff format|black|prettier|gofmt|cargo fmt)\b")),
    ("lint", re.compile(r"\b(ruff( check)?|eslint|flake8|pylint|mypy|golangci-lint|cargo clippy)\b")),
    ("lint", re.compile(r"\b(npm|pnpm|yarn) (run )?lint\b|\bmake (lint|check)\b")),
    ("test", re.compile(r"\b(pytest|tox|go test|cargo test|jest|vitest)\b")),
    ("test", re.compile(r"\b(npm|pnpm|yarn|bun) (run )?test\b|\bmake tests?\b")),
    ("build", re.compile(r"\b(go build|cargo build|python -m build|docker build|make build)\b")),
    ("build", re.compile(r"\b(npm|pnpm|yarn) (run )?build\b")),
)
TOOL_SECTIONS = (
    ("pyproject.toml", re.compile(r"^\[tool\.pytest"), "test", "pytest"),
    ("pyproject.toml", re.compile(r"^\[tool\.ruff\]"), "lint", "ruff check ."),
    ("pyproject.toml", re.compile(r"^\[tool\.ruff\]"), "format", "ruff format ."),
    ("pyproject.toml", re.compile(r"^\[tool\.mypy\]"), "lint", "mypy ."),
)


def command_kind(text: str) -> str | None:
    """The kind of a shell command line, or None when it is not a known command."""
    return next((kind for kind, pattern in COMMAND_KINDS if pattern.search(text)), None)


def makefile_commands(root: Path) -> list[Command]:
    """`make <target>` for each known target of the Makefile."""
    found = []
    for number, match in line_matches(root, "Makefile", MAKE_TARGET):
        if kind := MAKE_TARGETS.get(match.group(1)):
            found.append(Command(kind, f"make {match.group(1)}", "Makefile", number))
    return found


def package_commands(root: Path) -> list[Command]:
    """`npm run <script>` for the known scripts of package.json (`npm test` for test)."""
    found = []
    for number, match in line_matches(root, "package.json", PACKAGE_SCRIPT):
        name = match.group(1)
        command = "npm test" if name == "test" else f"npm run {name}"
        found.append(Command(MAKE_TARGETS.get(name, name), command, "package.json", number))
    return found


def ci_line_command(text: str) -> str | None:
    """The shell command on a CI line: a `run:` value, a script item or a block line."""
    body = text.strip().removeprefix("- ").strip()
    if body.startswith("run:"):
        body = body.removeprefix("run:").strip()
    elif YAML_KEY.match(body):
        return None
    return body if body and body not in {"|", ">"} else None


def ci_commands(root: Path) -> list[Command]:
    """Known commands in CI files."""
    found = []
    for rel in files_like(root, *CI_GLOBS):
        for number, text in numbered_lines(root, rel):
            command = ci_line_command(text)
            if command and (kind := command_kind(command)):
                found.append(Command(kind, command, rel, number))
    return found


def tool_commands(root: Path) -> list[Command]:
    """Commands implied by tool sections of pyproject.toml."""
    return [
        Command(kind, command, rel, number)
        for rel, pattern, kind, command in TOOL_SECTIONS
        for number, _ in line_matches(root, rel, pattern)
    ]


def repo_commands(root: Path) -> list[Command]:
    """Every found command, sorted by kind order, then file and line, without repeats."""
    found = {*makefile_commands(root), *package_commands(root), *ci_commands(root), *tool_commands(root)}
    return sorted(found, key=lambda item: (KINDS.index(item.kind), item.path, item.line, item.command))

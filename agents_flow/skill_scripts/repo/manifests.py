"""Stack facts from manifests: language versions and pinned dependencies, each with `file:line`.

The scan is line-based (no TOML or JSON parsing), so every fact keeps its line number.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from agents_flow.skill_scripts.repo.facts import Fact
from agents_flow.skill_scripts.repo.file_scan import files_like, line_matches

VERSION_KEYS = frozenset({"version", "edition", "rust-version", "node", "name"})


@dataclass(frozen=True)
class StackPattern:
    """Files to scan, the line pattern, and how a match becomes fact text (None skips it)."""

    globs: tuple[str, ...]
    pattern: re.Pattern[str]
    text: Callable[[re.Match[str]], str | None]


def dependency(match: re.Match[str]) -> str | None:
    """`name version`, unless the key is a version field of the manifest itself."""
    name, version = match.group(1), match.group(2) or match.group(3)
    return None if name in VERSION_KEYS else f"{name} {version}"


def prefixed(prefix: str) -> Callable[[re.Match[str]], str]:
    """Fact text `<prefix> <first group>`."""
    return lambda match: f"{prefix} {match.group(1)}"


def whole(match: re.Match[str]) -> str:
    return " ".join(match.group(1).split())


PIN = r"(?:==|>=|~=|<=|!=|<|>)"
STACK_PATTERNS = (
    StackPattern(("pyproject.toml",), re.compile(r'^requires-python\s*=\s*"([^"]+)"'), prefixed("python")),
    StackPattern(
        ("pyproject.toml",), re.compile(rf'^\s*"([A-Za-z0-9_.\-\[\]]+\s*{PIN}[^"]*)"\s*,?\s*$'), whole
    ),
    StackPattern(("requirements*.txt",), re.compile(rf"^([A-Za-z0-9_.\-\[\]]+\s*{PIN}\S+)"), whole),
    StackPattern((".python-version",), re.compile(r"^(\d\S*)"), prefixed("python")),
    StackPattern(("package.json",), re.compile(r'"node"\s*:\s*"([^"]+)"'), prefixed("node")),
    StackPattern(
        ("package.json",), re.compile(r'^\s*"(@?[\w./-]+)"\s*:\s*"([\^~>=<]*\d[^"]*)"()'), dependency
    ),
    StackPattern((".nvmrc",), re.compile(r"^v?(\d\S*)"), prefixed("node")),
    StackPattern(("go.mod",), re.compile(r"^go\s+(\S+)"), prefixed("go")),
    StackPattern(("go.mod",), re.compile(r"^\s+(\S+)\s+(v\d\S*)()"), dependency),
    StackPattern(("Cargo.toml",), re.compile(r'^edition\s*=\s*"([^"]+)"'), prefixed("rust edition")),
    StackPattern(("Cargo.toml",), re.compile(r'^rust-version\s*=\s*"([^"]+)"'), prefixed("rust")),
    StackPattern(
        ("Cargo.toml",),
        re.compile(r'^([\w-]+)\s*=\s*(?:"(\d[^"]*)"|\{[^}]*version\s*=\s*"([^"]+)")'),
        dependency,
    ),
)


def pattern_facts(root: Path, stack: StackPattern) -> list[Fact]:
    """Facts of one pattern over the files it names."""
    found = []
    for rel in files_like(root, *stack.globs):
        for number, match in line_matches(root, rel, stack.pattern):
            if text := stack.text(match):
                found.append(Fact(rel, number, text))
    return found


def stack_facts(root: Path) -> list[Fact]:
    """Every stack fact, sorted by file and line, without repeats."""
    return sorted({fact for stack in STACK_PATTERNS for fact in pattern_facts(root, stack)})

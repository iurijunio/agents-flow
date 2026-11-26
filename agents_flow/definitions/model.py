"""Neutral definitions: the validated form of `kit/agents/<name>.md` and `kit/skills/<name>/SKILL.md`."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path, PurePosixPath


class Tier(StrEnum):
    """Model strength the agent needs."""

    FAST = "fast"
    DEFAULT = "default"
    STRONG = "strong"


class Access(StrEnum):
    """Tools the agent may use."""

    READ_ONLY = "read-only"
    SHELL = "shell"
    EDIT = "edit"


@dataclass(frozen=True)
class AgentDefinition:
    """One agent, with partials already appended to the body."""

    name: str
    description: str
    tier: Tier
    access: Access
    partials: tuple[str, ...]
    body: str
    source: Path


class DefinitionError(Exception):
    """One or more definition files break the contract."""

    def __init__(self, issues: list[str]) -> None:
        self.issues = tuple(issues)
        super().__init__("\n".join(self.issues))


@dataclass(frozen=True)
class SkillFile:
    """A file of a skill folder other than `SKILL.md`, copied unchanged."""

    path: PurePosixPath
    content: str


@dataclass(frozen=True)
class SkillDefinition:
    """One skill, with partials already appended to the body."""

    name: str
    description: str
    partials: tuple[str, ...]
    body: str
    files: tuple[SkillFile, ...]
    source: Path

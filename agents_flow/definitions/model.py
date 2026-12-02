"""Neutral definitions: the validated form of agent and skill files of a kit."""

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


class Role(StrEnum):
    """Where the agent runs: under the main agent, or as the main agent itself."""

    SUBAGENT = "subagent"
    MAIN = "main"


MAIN_AGENT_NAME = "orchestrator"
"""The one name a main agent may have; tool configs point at it."""


@dataclass(frozen=True)
class AgentDefinition:
    """One agent, with partials already appended to the body.

    `ask_before` names the subagents whose calls the user approves each time (main agent only).
    """

    name: str
    description: str
    tier: Tier
    access: Access
    partials: tuple[str, ...]
    body: str
    source: Path
    role: Role = Role.SUBAGENT
    ask_before: tuple[str, ...] = ()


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
    scripts: tuple[str, ...] = ()
    status: str | None = None

"""Neutral agent definition: the validated form of one `kit/agents/<name>.md` file."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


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

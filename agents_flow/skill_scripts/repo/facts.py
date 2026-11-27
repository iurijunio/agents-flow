"""A found fact or command with its `file:line`."""

from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Fact:
    """One finding. `path` is project-relative with forward slashes; `line` is 1-based."""

    path: str
    line: int
    text: str

    def label(self) -> str:
        return f"{self.text} — {self.path}:{self.line}"


@dataclass(frozen=True, order=True)
class Command:
    """A test, lint, format or build command and where it is declared."""

    kind: str
    command: str
    path: str
    line: int

    def label(self) -> str:
        return f"{self.kind}: {self.command} — {self.path}:{self.line}"

"""What one installer run was asked to do, and how it talks to the user."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


class RunStoppedError(Exception):
    """The run stops with a message for the user and exit code 1."""


@dataclass(frozen=True)
class RunOptions:
    """Command line choices. `tools` is None when the installer must detect them."""

    kit: Path
    target: Path
    tools: tuple[str, ...] | None
    python: str
    dry_run: bool = False
    yes: bool = False
    force: bool = False


class Prompter(Protocol):
    """Asks the user. A run with `--yes` or `--dry-run` gets the defaults."""

    def confirm(self, question: str, default: bool) -> bool:
        """A yes/no answer."""
        ...

    def text(self, question: str, default: str) -> str:
        """A line of text."""
        ...


class DefaultPrompter:
    """Answers every question with its default and asks nothing."""

    def confirm(self, question: str, default: bool) -> bool:
        """The default answer."""
        return default

    def text(self, question: str, default: str) -> str:
        """The default answer."""
        return default


class ConsolePrompter:
    """Asks on the terminal; an empty answer takes the default."""

    def confirm(self, question: str, default: bool) -> bool:
        """Ask until the answer is yes, no or empty."""
        hint = "[Y/n]" if default else "[y/N]"
        while True:
            answer = input(f"{question} {hint} ").strip().lower()
            if not answer:
                return default
            if answer in {"y", "yes", "n", "no"}:
                return answer.startswith("y")

    def text(self, question: str, default: str) -> str:
        """One line, or the default when empty."""
        answer = input(f"{question} [{default}] ").strip()
        return answer or default


def prompter_for(options: RunOptions) -> Prompter:
    """Defaults for `--yes` and `--dry-run`, the terminal otherwise."""
    return DefaultPrompter() if options.yes or options.dry_run else ConsolePrompter()

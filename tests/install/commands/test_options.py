"""Prompters."""

from pathlib import Path

import pytest

from agents_flow.install.commands.options import ConsolePrompter, DefaultPrompter, RunOptions, prompter_for


def test_default_prompter() -> None:
    assert DefaultPrompter().confirm("q", True) is True
    assert DefaultPrompter().text("q", "d") == "d"


def test_console_prompter(monkeypatch: pytest.MonkeyPatch) -> None:
    answers = iter(["maybe", "y", "", "opus"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    prompter = ConsolePrompter()
    assert prompter.confirm("q", False) is True
    assert prompter.text("q", "d") == "d"
    assert prompter.text("q", "d") == "opus"


def test_prompter_for_yes() -> None:
    options = RunOptions(Path("k"), Path("t"), None, "python", yes=True)
    assert isinstance(prompter_for(options), DefaultPrompter)

"""Install questions and their defaults."""

from agents_flow.config.model import Config
from agents_flow.install.commands.dialogs import ask_conflicts, ask_move, ask_offers, ask_tiers, takes_kit
from agents_flow.install.commands.offers import Offer
from agents_flow.install.plan.actions import CONFLICT, Action, Plan
from agents_flow.install.plan.choices import Choices
from tests.install.commands.conftest import ScriptedPrompter


def test_offers_split_by_answer() -> None:
    offers = [Offer("test", "make test", "Makefile:1"), Offer("lint", "ruff check {path}", "x:1", "py")]
    accepted, declined = ask_offers(ScriptedPrompter({"make test": True}), offers)
    assert accepted == offers[:1]
    assert declined == offers[1:]


def test_tiers_keep_by_default() -> None:
    assert ask_tiers(ScriptedPrompter(), Config(), ("claude",)).empty


def test_tiers_return_only_changed_models() -> None:
    prompter = ScriptedPrompter({"Keep the default": False, "claude strong": "opus-max"})
    additions = ask_tiers(prompter, Config(), ("claude",))
    assert additions.tables == {"tiers.claude": {"strong": "opus-max"}}


def test_move_asked_only_with_offer() -> None:
    prompter = ScriptedPrompter({"Move it": True})
    assert ask_move(prompter, "") is False
    assert prompter.asked == []
    assert ask_move(prompter, "old rules") is True


def test_conflicts_default_to_user() -> None:
    plan = Plan(
        (
            Action(CONFLICT, ".claude/agents/a.md", "mine", "kit"),
            Action(CONFLICT, ".claude/settings.json", "false", "true", pointer="/sandbox/enabled"),
        )
    )
    choices = ask_conflicts(ScriptedPrompter(), plan)
    assert choices == Choices(
        {".claude/agents/a.md": "user"}, {".claude/settings.json": {"/sandbox/enabled": "user"}}
    )
    assert not takes_kit(choices)
    taken = ask_conflicts(ScriptedPrompter({"/sandbox/enabled": True}), plan)
    assert takes_kit(taken)

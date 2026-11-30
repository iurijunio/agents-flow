"""Questions an install asks: found commands, model tiers, the CLAUDE.md move, conflicts.

Every question has a default that keeps the project as it is; `--yes` and `--dry-run` take it.
"""

from collections.abc import Sequence

from agents_flow.config.edit import ConfigAdditions
from agents_flow.config.model import TIER_NAMES, Config
from agents_flow.install.commands import texts
from agents_flow.install.commands.offers import Offer
from agents_flow.install.commands.options import Prompter
from agents_flow.install.merge.result import CHOICE_KIT, CHOICE_USER
from agents_flow.install.plan.actions import CONFLICT, Plan
from agents_flow.install.plan.choices import Choices


def ask_offers(prompter: Prompter, offers: Sequence[Offer]) -> tuple[list[Offer], list[Offer]]:
    """Ask each offer one by one; return (accepted, declined)."""
    accepted, declined = [], []
    for offer in offers:
        chosen = prompter.confirm(texts.ASK_OFFER.format(label=offer.label()), False)
        (accepted if chosen else declined).append(offer)
    return accepted, declined


def ask_tiers(prompter: Prompter, config: Config, tools: Sequence[str]) -> ConfigAdditions:
    """One model offer: keep the tiers, or set `[tiers.<tool>]` keys that change (empty = keep)."""
    if prompter.confirm(texts.ASK_KEEP_TIERS, True):
        return ConfigAdditions()
    tables: dict[str, dict[str, str]] = {}
    for tool in tools:
        current = config.tiers.get(tool, {})
        answers = {
            tier: prompter.text(texts.ASK_TIER.format(tool=tool, tier=tier), current.get(tier, ""))
            for tier in TIER_NAMES
        }
        tables[f"tiers.{tool}"] = {
            tier: model for tier, model in answers.items() if model and model != current.get(tier)
        }
    return ConfigAdditions(tables=tables)


def ask_move(prompter: Prompter, offer: str) -> bool:
    """Ask to move the CLAUDE.md content into AGENTS.md below the kit block."""
    return bool(offer) and prompter.confirm(texts.ASK_MOVE, False)


def ask_conflicts(prompter: Prompter, plan: Plan) -> Choices:
    """Ask, per conflict, whether to take the kit's version; the default keeps the user's."""
    files: dict[str, str] = {}
    shared: dict[str, dict[str, str]] = {}
    for action in plan.of_kind(CONFLICT):
        if action.pointer:
            question = texts.ASK_SHARED_CONFLICT.format(
                path=action.path, pointer=action.pointer, user=action.before, kit=action.after
            )
            shared.setdefault(action.path, {})[action.pointer] = choice(prompter, question)
        else:
            files[action.path] = choice(prompter, texts.ASK_FILE_CONFLICT.format(path=action.path))
    return Choices(files, shared)


def choice(prompter: Prompter, question: str) -> str:
    """The choice "kit" when the user takes the kit's version, else "user"."""
    return CHOICE_KIT if prompter.confirm(question, False) else CHOICE_USER


def takes_kit(choices: Choices) -> bool:
    """True when any answer takes the kit's version (the plan must be made again)."""
    shared = (value for item in choices.shared.values() for value in item.values())
    return CHOICE_KIT in (*choices.files.values(), *shared)

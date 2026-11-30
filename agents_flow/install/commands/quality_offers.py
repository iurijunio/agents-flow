"""Quality gate questions at install: the pre-commit hook offer and the English rule.

Each is asked once. `update` asks for the hook only when the manifest has none and the user did
not decline it, and for the English rule only when the config has it off and it was not
declined. `--yes` takes the defaults (no), so both are listed as offered, not added.
"""

from dataclasses import dataclass, field
from pathlib import Path

from agents_flow.config.edit import ConfigAdditions
from agents_flow.config.model import Config
from agents_flow.config.quality_choices import ENGLISH_KEY
from agents_flow.config.quality_choices import TABLE as QUALITY_TABLE
from agents_flow.install.commands import texts
from agents_flow.install.commands.options import Prompter
from agents_flow.install.manifest import Install
from agents_flow.install.pre_commit import HookPlace, hook_mode, hook_place

PRE_COMMIT_ID = "quality:pre-commit:hook"
ENGLISH_ID = "quality:english:true"


@dataclass(frozen=True)
class QualityOffer:
    """A quality question the user may decline; `ident` goes to the manifest's `declined`."""

    ident: str
    text: str

    def label(self) -> str:
        """Text of the report line."""
        return self.text


PRE_COMMIT_OFFER = QualityOffer(PRE_COMMIT_ID, texts.PRE_COMMIT_LABEL)
ENGLISH_OFFER = QualityOffer(ENGLISH_ID, texts.ENGLISH_LABEL)


@dataclass(frozen=True)
class HookSetup:
    """The pre-commit hook of this run: where it goes and whether the kit writes it."""

    place: HookPlace
    mode: str


@dataclass(frozen=True)
class QualityAnswers:
    """The hook to set up (None: none), the config additions and the offers declined now."""

    hook: HookSetup | None = None
    additions: ConfigAdditions = field(default_factory=ConfigAdditions)
    declined: tuple[QualityOffer, ...] = ()


def ask_hook(prompter: Prompter, target: Path, previous: Install | None) -> tuple[HookSetup | None, bool]:
    """The hook setup and whether the user declined it now. Not a git repository: no hook."""
    place = hook_place(target)
    if place is None:
        return None, False
    if not (previous and previous.pre_commit):
        if previous and PRE_COMMIT_ID in previous.declined:
            return None, False
        if not prompter.confirm(texts.ASK_PRE_COMMIT, False):
            return None, True
    return HookSetup(place, hook_mode(place)), False


def ask_english(prompter: Prompter, config: Config, previous: Install | None) -> tuple[ConfigAdditions, bool]:
    """`[quality] english = true` when the user says yes, and whether the user declined it now."""
    if config.quality.english or (previous and ENGLISH_ID in previous.declined):
        return ConfigAdditions(), False
    if prompter.confirm(texts.ASK_ENGLISH, False):
        return ConfigAdditions(tables={QUALITY_TABLE: {ENGLISH_KEY: True}}), False
    return ConfigAdditions(), True


def ask_quality(prompter: Prompter, target: Path, config: Config, previous: Install | None) -> QualityAnswers:
    """Ask the hook offer, then the English question."""
    hook, hook_declined = ask_hook(prompter, target, previous)
    additions, english_declined = ask_english(prompter, config, previous)
    pairs = ((hook_declined, PRE_COMMIT_OFFER), (english_declined, ENGLISH_OFFER))
    declined = tuple(offer for said_no, offer in pairs if said_no)
    return QualityAnswers(hook, additions, declined)

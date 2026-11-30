"""`install` and `update` before the plan is applied: project questions, then the plan.

`update` is the same flow on a project with a manifest: offers skip what the config has and what
the user declined before, and the model offer is skipped.
"""

from dataclasses import dataclass, replace
from pathlib import PurePosixPath

from agents_flow.config.edit import ConfigAdditions, edited_config
from agents_flow.config.key_lines import located
from agents_flow.config.model import Config, ConfigError
from agents_flow.config.paths import CONFIG_FILE, DATA_FOLDER
from agents_flow.config.store import parse_config_text, read_config_text
from agents_flow.formats.basic_strings import BOM
from agents_flow.install.commands import dialogs
from agents_flow.install.commands.gather import CODEX_HOOKS, KitRequest, gather
from agents_flow.install.commands.git_state import is_tracked
from agents_flow.install.commands.offers import Offer, accepted_additions, found_offers
from agents_flow.install.commands.options import Prompter, RunOptions
from agents_flow.install.instructions import claude_move_offer
from agents_flow.install.kit_permissions import KitPermissions, kit_permissions
from agents_flow.install.manifest import Install, current_machine
from agents_flow.install.plan.actions import Plan, file_action
from agents_flow.install.plan.build import PlanInput, build_plan
from agents_flow.install.plan.choices import Choices, Previous, read_previous
from agents_flow.permissions.rules import PermissionSet

CONFIG = PurePosixPath(DATA_FOLDER, CONFIG_FILE).as_posix()


@dataclass(frozen=True)
class Session:
    """One run: its options, how it asks, and the install it records."""

    options: RunOptions
    prompter: Prompter
    install: Install


@dataclass(frozen=True)
class Answers:
    """What the user chose before the plan."""

    config_before: str | None
    config_text: str | None
    config: Config
    permissions: PermissionSet
    declined: tuple[Offer, ...] = ()
    move_claude: bool = False
    codex_hooks_tracked: bool = False


def permissions_for(session: Session, config: Config, text: str | None) -> PermissionSet:
    """The permission set this run renders with `config`. Raise ConfigError with the line in `text`."""
    options = session.options
    try:
        return kit_permissions(KitPermissions(options.kit, config, session.install.tools, options.python))
    except ConfigError as error:
        raise located(error, (text or "").removeprefix(BOM)) from error


def offered_additions(
    session: Session, config: Config, permissions: PermissionSet, previous: Previous
) -> tuple[ConfigAdditions, list[Offer]]:
    """Ask the found command offers (and the model offer on a first install)."""
    options, tools = session.options, session.install.tools
    declined_before = previous.manifest.install.declined if previous.manifest else ()
    offers = found_offers(options.target, config, permissions, declined_before)
    accepted, declined = dialogs.ask_offers(session.prompter, offers)
    additions = accepted_additions(accepted, config)
    if previous.manifest is None:
        tiers = dialogs.ask_tiers(session.prompter, config, tools)
        additions = ConfigAdditions(additions.lists, {**additions.tables, **tiers.tables})
    return additions, declined


def project_answers(session: Session, previous: Previous) -> Answers:
    """Run the offers and the move question; return the edited config and the answers."""
    target = session.options.target
    text, config = read_config_text(target)
    permissions = permissions_for(session, config, text)
    additions, declined = offered_additions(session, config, permissions, previous)
    new_text = edited_config(text, additions)
    if new_text != text and new_text is not None:
        config = parse_config_text(new_text)
        permissions = permissions_for(session, config, new_text)
    move = dialogs.ask_move(session.prompter, claude_move_offer(target))
    tracked = "codex" in session.install.tools and is_tracked(target, CODEX_HOOKS)
    return Answers(text, new_text, config, permissions, tuple(declined), move, tracked)


def recorded_install(session: Session, answers: Answers, previous: Previous) -> Install:
    """The install to record, with every declined offer so far."""
    before = previous.manifest.install.declined if previous.manifest else ()
    declined = tuple(dict.fromkeys((*before, *(offer.ident for offer in answers.declined))))
    return replace(session.install, declined=declined)


def kit_request(session: Session, answers: Answers) -> KitRequest:
    """The gather input of this run."""
    options, tools = session.options, session.install.tools
    ignored = "codex" in tools and not answers.codex_hooks_tracked
    return KitRequest(
        options.kit,
        options.target,
        tools,
        options.python,
        answers.config,
        answers.permissions,
        answers.move_claude,
        ignored,
    )


def make_plan(session: Session, answers: Answers, previous: Previous, choices: Choices) -> Plan:
    """The full plan: the config edit first, then kit files, shared files, machine and manifest."""
    target = session.options.target
    gathered = gather(kit_request(session, answers), previous, choices)
    install = recorded_install(session, answers, previous)
    machine = current_machine(target, session.options.python)
    plan = build_plan(PlanInput(target, install, gathered.files, gathered.merges, machine, previous, choices))
    config_action = file_action(CONFIG, answers.config_before, answers.config_text)
    return replace(plan, actions=(config_action, *plan.actions))


def planned(session: Session) -> tuple[Plan, Answers]:
    """Ask the project questions, plan, ask the conflicts, and plan again when the kit is taken."""
    previous = read_previous(session.options.target)
    answers = project_answers(session, previous)
    plan = make_plan(session, answers, previous, Choices())
    choices = dialogs.ask_conflicts(session.prompter, plan)
    if dialogs.takes_kit(choices):
        plan = make_plan(session, answers, previous, choices)
    return plan, answers

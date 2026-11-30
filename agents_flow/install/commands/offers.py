"""Project offers at install: found test, lint and format commands, migration folders, model tiers.

`repo_map` finds the commands and folders; an item already in the config, or a folder the kit
globs already guard, is not offered. Accepted items become `ConfigAdditions`.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from agents_flow.config.edit import ConfigAdditions
from agents_flow.config.model import DEFAULT_TEST_PATTERNS, Config
from agents_flow.config.test_patterns import to_pattern
from agents_flow.formats.path_globs import matches
from agents_flow.install.commands import texts
from agents_flow.permissions.rules import PermissionSet
from agents_flow.skill_scripts.repo.commands import repo_commands
from agents_flow.skill_scripts.repo.facts import Command
from agents_flow.skill_scripts.repo.layout import migration_folders
from agents_flow.skill_scripts.repo.proposal import file_commands

TEST = "test"
FILE_KINDS = {"lint": "lint", "format": "format"}
MIGRATION = "migration"
PROBE = "agents-flow-probe.sql"


@dataclass(frozen=True)
class Offer:
    """One item the user may accept. `key` is the file extension for lint and format."""

    kind: str
    value: str
    where: str
    key: str = ""

    def label(self) -> str:
        """Text of the question."""
        name = f"{self.kind} ({self.key})" if self.key else self.kind
        return texts.OFFER_LABEL.format(name=name, value=self.value, where=self.where)

    @property
    def ident(self) -> str:
        """Stable id the manifest keeps for a declined offer (no `file:line`, which moves)."""
        return ":".join(filter(None, (self.kind, self.key, self.value)))


def test_offers(found: Sequence[Command], config: Config) -> list[Offer]:
    """Test commands no config pattern matches."""
    patterns = config.test_patterns
    return [
        Offer(TEST, item.command, f"{item.path}:{item.line}")
        for item in found
        if item.kind == TEST and not any(re.search(pattern, item.command) for pattern in patterns)
    ]


def file_offers(found: Sequence[Command], config: Config) -> list[Offer]:
    """Lint and format commands per extension the config has no command for."""
    tables = {"lint": config.lint_commands, "format": config.format_commands}
    offers: dict[tuple[str, str], Offer] = {}
    for item in found:
        if item.kind not in FILE_KINDS:
            continue
        for extension, command in file_commands([item], item.kind).items():
            if extension not in tables[item.kind]:
                where = f"{item.path}:{item.line}"
                offers.setdefault((item.kind, extension), Offer(item.kind, command, where, extension))
    return list(offers.values())


def migration_offers(root: Path, config: Config, permissions: PermissionSet) -> list[Offer]:
    """Migration folders that neither the kit path rules nor `contract_paths` guard."""
    kit_globs = [path for rule in permissions.rules for path in rule.claude_paths]
    globs = [*kit_globs, *config.contract_paths]
    return [
        Offer(MIGRATION, f"{folder}**", folder)
        for folder in migration_folders(root)
        if not matches(folder + PROBE, globs)
    ]


def found_offers(
    root: Path, config: Config, permissions: PermissionSet, declined: tuple[str, ...] = ()
) -> list[Offer]:
    """Every offer for the project at `root` the user has not declined before, in a stable order."""
    found = sorted(repo_commands(root))
    offers = [
        *test_offers(found, config),
        *file_offers(found, config),
        *migration_offers(root, config, permissions),
    ]
    return [offer for offer in offers if offer.ident not in declined]


def accepted_additions(accepted: Sequence[Offer], config: Config) -> ConfigAdditions:
    """Config additions for the accepted offers. Test patterns keep the defaults they replace."""
    lists: dict[str, tuple[str, ...]] = {}
    tests = [to_pattern(offer.value) for offer in accepted if offer.kind == TEST]
    if tests:
        lists["test_patterns"] = (*(config.test_patterns or DEFAULT_TEST_PATTERNS), *tests)
    folders = [offer.value for offer in accepted if offer.kind == MIGRATION]
    if folders:
        lists["contract_paths"] = (*config.contract_paths, *folders)
    tables = {
        kind: {offer.key: offer.value for offer in accepted if offer.kind == kind} for kind in FILE_KINDS
    }
    return ConfigAdditions(lists, {kind: pairs for kind, pairs in tables.items() if pairs})

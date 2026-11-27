"""`repo_map` skill script: a read-only fact map of the repository for the `discovery` skill.

Prints the stack and versions, the test, lint, format and build commands, the top folders, rule
files and migration folders, each finding with `file:line`, then a `.agents-flow/config.toml`
proposal built from the commands. Writes nothing.
"""

import argparse
from collections.abc import Sequence
from pathlib import Path

from agents_flow.hooks.text_lists import short_list
from agents_flow.skill_scripts.common.script_io import EXIT_OK, emit, parse_args
from agents_flow.skill_scripts.repo import commands, layout, manifests, proposal

SECTION_CAPS = {"stack": 16, "commands": 12, "rules": 8, "migrations": 5}


def section(title: str, entries: Sequence[str], cap: int) -> list[str]:
    """`<title>:` and up to `cap` entries, then the count of the others; `none` when empty."""
    if not entries:
        return [f"{title}: none"]
    shown = [f"- {entry}" for entry in entries[:cap]]
    rest = len(entries) - cap
    return [f"{title}:", *shown, *([f"- ... {rest} more"] if rest > 0 else [])]


def map_lines(root: Path) -> list[str]:
    """Every section of the map, then the config proposal."""
    found = commands.repo_commands(root)
    lines = [
        *section("Stack", [fact.label() for fact in manifests.stack_facts(root)], SECTION_CAPS["stack"]),
        *section("Commands", [item.label() for item in found], SECTION_CAPS["commands"]),
        f"Top folders: {short_list(layout.top_folders(root))}",
        *section("Rule files", [f"{rel}:1" for rel in layout.rule_files(root)], SECTION_CAPS["rules"]),
        *section("Migration folders", layout.migration_folders(root), SECTION_CAPS["migrations"]),
    ]
    if config := proposal.proposal_lines(found):
        lines += [f"Proposal for {proposal.CONFIG} (ask the user before writing it):", *config]
    return lines


def build_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(
        prog="repo_map.py",
        description="Print a read-only fact map of the repository with file:line references.",
    )


def main(argv: list[str], root: Path) -> int:
    """Print the map; exit 0, or 2 on a usage error."""
    args = parse_args(build_parser(), argv)
    if isinstance(args, int):
        return args
    emit(map_lines(root))
    return EXIT_OK

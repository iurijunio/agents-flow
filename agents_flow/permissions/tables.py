"""Format 2 tables of `rules.toml`: `[secrets]`, `[safe_commands]` and `[sandbox]`.

Contract: the end of "Permission rules format" in docs/design.md.
"""

from dataclasses import dataclass
from enum import StrEnum

from agents_flow.permissions.fields import check_table, choice, required_bool, required_text, string_list

SECRETS_KEYS = frozenset({"paths", "except"})
SAFE_KEYS = frozenset({"commands"})
SANDBOX_KEYS = frozenset({"mode", "network"})


class SandboxMode(StrEnum):
    """Where the tool's sandbox lets commands write."""

    WORKSPACE = "workspace"


@dataclass(frozen=True)
class Secrets:
    """Path globs no tool may read (`paths`), minus the readable `exceptions` (`except`)."""

    paths: tuple[str, ...] = ()
    exceptions: tuple[str, ...] = ()


@dataclass(frozen=True)
class Sandbox:
    """The sandbox each tool runs commands in."""

    mode: SandboxMode
    network: bool


def parse_secrets(value: object) -> Secrets:
    """`[secrets]`: both keys optional, each a list of globs."""
    table = check_table("[secrets]", value, SECRETS_KEYS)
    return Secrets(
        paths=string_list("[secrets]", "paths", table.get("paths", [])),
        exceptions=string_list("[secrets]", "except", table.get("except", [])),
    )


def parse_safe_commands(value: object) -> tuple[str, ...]:
    """`[safe_commands]`: command prefixes, words split by one space."""
    table = check_table("[safe_commands]", value, SAFE_KEYS)
    return string_list("[safe_commands]", "commands", table.get("commands", []))


def parse_sandbox(value: object) -> Sandbox:
    """`[sandbox]`: `mode` and `network` are required."""
    table = check_table("[sandbox]", value, SANDBOX_KEYS)
    mode = choice("[sandbox]", SandboxMode, required_text("[sandbox]", table, "mode"))
    return Sandbox(mode=mode, network=required_bool("[sandbox]", table, "network"))

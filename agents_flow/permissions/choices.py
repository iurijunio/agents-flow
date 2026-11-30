"""The project's `[permissions]` choices applied to a permission set: what both the installer and the
hooks see.

Rules whose id is in `off` are dropped; `secrets_add` joins the secret paths and `secrets_except`
joins the exceptions. Ids are checked against the rules in `agents_flow/permissions/project.py`;
here an unknown id drops nothing, so a hook never fails on a stale config.
"""

from dataclasses import replace

from agents_flow.config.model import PermissionChoices
from agents_flow.permissions.rules import PermissionSet
from agents_flow.permissions.tables import Secrets


def joined(first: tuple[str, ...], second: tuple[str, ...]) -> tuple[str, ...]:
    """Both tuples in order, without repeats."""
    return tuple(dict.fromkeys((*first, *second)))


def apply_choices(permissions: PermissionSet, choices: PermissionChoices) -> PermissionSet:
    """The set without the rules turned off and with the project's secret globs joined."""
    off = frozenset(choices.off)
    secrets = Secrets(
        paths=joined(permissions.secrets.paths, choices.secrets_add),
        exceptions=joined(permissions.secrets.exceptions, choices.secrets_except),
    )
    rules = tuple(rule for rule in permissions.rules if rule.id not in off)
    return replace(permissions, rules=rules, secrets=secrets)

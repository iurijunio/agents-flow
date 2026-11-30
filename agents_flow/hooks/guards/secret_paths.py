"""Secret paths of the vendored `rules.toml` (`[secrets]`) with the project's `[permissions]`
`secrets_add` and `secrets_except` joined, for the read guard.

Claude and OpenCode deny these reads natively; Codex has no read rule, so the read guard blocks
shell reads of them. A missing or bad rules file logs a warning and leaves no secrets.
"""

import logging
from pathlib import Path

from agents_flow.config.model import PermissionChoices
from agents_flow.config.paths import rules_path
from agents_flow.formats.path_globs import matches
from agents_flow.hooks.shell_words import operands, program_name, stages
from agents_flow.permissions.choices import apply_choices
from agents_flow.permissions.rules import RulesError, read_permissions
from agents_flow.permissions.tables import Secrets

LOGGER = logging.getLogger(__name__)
SECRET_READERS = frozenset(
    {"cat", "type", "get-content", "gc", "head", "tail", "less", "more", "bat", "nl", "tac"}
    | {"grep", "rg", "findstr", "select-string", "sls", "sed", "awk", "cut", "sort", "uniq", "strings"}
    | {"xxd", "od", "hexdump", "base64", "cp", "copy", "copy-item", "source", "."}
)


def load_secrets(root: Path, choices: PermissionChoices) -> Secrets:
    """The vendored secrets with the project's choices; only the project's when the rules are bad."""
    try:
        permissions = read_permissions(rules_path(root))
    except RulesError as error:
        LOGGER.warning("agents-flow: permission rules ignored, only project secret paths: %s", error)
        return Secrets(choices.secrets_add, choices.secrets_except)
    return apply_choices(permissions, choices).secrets


def is_secret(rel: str, secrets: Secrets) -> bool:
    """True when the project-relative path matches a secret glob and no exception."""
    clean = rel.replace("\\", "/")
    return matches(clean, secrets.paths) and not matches(clean, secrets.exceptions)


def shell_file_operands(command: str) -> list[str]:
    """Operands of every stage whose program reads or copies files."""
    return [
        word
        for stage in stages(command)
        if program_name(stage[0]) in SECRET_READERS
        for word in operands(stage)
    ]

"""Codex: sandbox and approval keys in the project's `.codex/config.toml`.

The kit owns one block at the top of the file, between two marker comments. Top-level keys must
come before any table, so the block uses a dotted key for `sandbox_workspace_write`. A second
install replaces the block and keeps the rest. A project that already sets one of these keys
itself gets an error instead of a silent override (dev install only; the full merge comes with
the installer stage). Codex reads a project config only after the user trusts the project.
"""

import tomllib
from pathlib import Path, PurePosixPath

from agents_flow.install.tool_config.json_files import ConfigFileError
from agents_flow.install.writer import resolve_inside
from agents_flow.permissions.tables import Sandbox, SandboxMode
from agents_flow.render.rendered import RenderedFile

CONFIG_FILE = PurePosixPath(".codex/config.toml")
BEGIN = "# agents-flow: begin (generated from kit/permissions/rules.toml; do not edit)"
END = "# agents-flow: end"
OWNED_KEYS = ("sandbox_mode", "approval_policy", "sandbox_workspace_write")
SANDBOX_MODES = {SandboxMode.WORKSPACE: "workspace-write"}


def block_text(sandbox: Sandbox) -> str:
    """The kit block, markers included."""
    network = "true" if sandbox.network else "false"
    return "\n".join(
        [
            BEGIN,
            f'sandbox_mode = "{SANDBOX_MODES[sandbox.mode]}"',
            'approval_policy = "on-request"',
            f"sandbox_workspace_write.network_access = {network}",
            END,
        ]
    )


def without_block(text: str) -> str:
    """The file text without the kit block of an earlier install."""
    lines = text.splitlines()
    if BEGIN not in lines:
        return text
    start = lines.index(BEGIN)
    if END not in lines[start:]:
        raise ConfigFileError(f"{CONFIG_FILE}: '{BEGIN}' has no end marker")
    end = lines.index(END, start)
    return "\n".join(lines[:start] + lines[end + 1 :]).strip("\n")


def checked_project_text(text: str) -> str:
    """The project's own TOML, when it is valid and leaves the kit keys alone."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ConfigFileError(f"{CONFIG_FILE}: {error}") from error
    taken = [key for key in OWNED_KEYS if key in data]
    if taken:
        raise ConfigFileError(f"{CONFIG_FILE}: remove {', '.join(taken)}; agents-flow sets them")
    return text


def config_file(target: Path, sandbox: Sandbox) -> RenderedFile:
    """The project config: the kit block, then the project's own content."""
    path = resolve_inside(target, CONFIG_FILE)
    try:
        existing = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    except (OSError, UnicodeDecodeError) as error:
        raise ConfigFileError(f"{CONFIG_FILE}: {error}") from error
    project = checked_project_text(without_block(existing))
    parts = [block_text(sandbox), project.strip("\n")]
    return RenderedFile(CONFIG_FILE, "\n\n".join(part for part in parts if part) + "\n")

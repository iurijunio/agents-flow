"""Dev install: the files a scratch project needs to test the hooks inside each real tool.

Writes the tool configs (permission rules, sandbox and hook entries), the vendored hook and
skill script code, the kit `AGENTS.md` with a `CLAUDE.md` pointer (only when the target has
neither), and a `.gitignore` line for the hook state. The skill launchers and
`.agents-flow/rules/` come from the renderer. The full installer (dry run, manifest, update,
uninstall) comes in a later stage.
"""

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import agents_flow
from agents_flow.config.model import ConfigError
from agents_flow.config.paths import DATA_FOLDER, STATE_FOLDER
from agents_flow.config.store import locate_error, read_config
from agents_flow.install.instructions import instruction_files
from agents_flow.install.kit_permissions import KitPermissions, kit_permissions
from agents_flow.install.tool_config import claude, codex, opencode
from agents_flow.install.vendor import vendor_files
from agents_flow.install.writer import resolve_inside
from agents_flow.permissions.rules import KIT_RULES, PermissionSet
from agents_flow.render.rendered import RenderedFile

GITIGNORE = PurePosixPath(".gitignore")
STATE_LINE = f"{DATA_FOLDER}/{STATE_FOLDER}/"
ConfigWriter = Callable[[Path, PermissionSet, str], list[RenderedFile]]
CONFIG_WRITERS: dict[str, ConfigWriter] = {
    "claude": claude.files,
    "codex": codex.files,
    "opencode": opencode.files,
}


def default_python() -> str:
    """Python command the hooks run: `python` on Windows, `python3` elsewhere."""
    return "python" if os.name == "nt" else "python3"


def package_folder() -> Path:
    """The `agents_flow` package folder that is vendored."""
    return Path(agents_flow.__file__).resolve().parent


def is_inside_source(target: Path) -> bool:
    """True when the target is inside the repository of the running package."""
    return target.resolve().is_relative_to(package_folder().parent)


@dataclass(frozen=True)
class DevInstall:
    """What to install: the kit folder, the target project, the tools and the Python command."""

    kit: Path
    target: Path
    tools: tuple[str, ...]
    python: str


def gitignore_files(target: Path) -> list[RenderedFile]:
    """The target `.gitignore` with the hook state line appended, or nothing when it is there."""
    path = resolve_inside(target, GITIGNORE)
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    if STATE_LINE in text.splitlines():
        return []
    separator = "" if not text or text.endswith("\n") else "\n"
    return [RenderedFile(GITIGNORE, f"{text}{separator}{STATE_LINE}\n")]


def install_permissions(request: DevInstall) -> PermissionSet:
    """The kit permissions with the target's `[permissions]` choices and the generated safe commands."""
    try:
        config = read_config(request.target)
        return kit_permissions(KitPermissions(request.kit, config, request.tools, request.python))
    except ConfigError as error:
        raise locate_error(request.target, error) from error


def dev_install_files(request: DevInstall) -> list[RenderedFile]:
    """Every dev install file except agents and skills.

    Raise RulesError, ConfigError, MergeError, ProjectFileError or InstructionsError on bad input.
    """
    rules_file = request.kit / KIT_RULES
    permissions = install_permissions(request)
    configs = [
        file
        for tool in request.tools
        for file in CONFIG_WRITERS[tool](request.target, permissions, request.python)
    ]
    vendored = vendor_files(package_folder(), rules_file)
    instructions = instruction_files(request.kit, request.target)
    return configs + vendored + instructions + gitignore_files(request.target)

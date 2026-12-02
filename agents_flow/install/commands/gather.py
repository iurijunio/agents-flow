"""Collect what an install or update writes: the whole kit files and one merge per shared file.

Tools dropped since the last run are merged with no kit entries, so their entries go away.
"""

from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from agents_flow.config.model import Config
from agents_flow.config.paths import DATA_FOLDER, STATE_FOLDER
from agents_flow.install.dev_install import package_folder
from agents_flow.install.instructions import (
    AGENTS_FILE,
    CLAUDE_FILE,
    InstructionsMerge,
    instruction_merges,
    read_kit_agents,
)
from agents_flow.install.merge.gitignore import GITIGNORE_FILE, merge_gitignore
from agents_flow.install.merge.prior import PriorState
from agents_flow.install.merge.result import MergeResult
from agents_flow.install.plan.choices import Choices, Previous, merge_prior
from agents_flow.install.tool_config import claude, codex, opencode
from agents_flow.install.tool_config.request import ConfigRequest, ToolOutput
from agents_flow.install.vendor import vendor_files
from agents_flow.install.writer import read_project_text
from agents_flow.permissions.rules import KIT_RULES, PermissionSet
from agents_flow.render.kit_render import render_kit

TOOL_MERGES = {"claude": claude.merge, "codex": codex.merge, "opencode": opencode.merge}
STATE_LINE = f"{DATA_FOLDER}/{STATE_FOLDER}/"
CODEX_HOOKS = str(codex.HOOKS_FILE)
INSTRUCTION_PATHS = (str(AGENTS_FILE), str(CLAUDE_FILE), GITIGNORE_FILE)


@dataclass(frozen=True)
class KitRequest:
    """One run's inputs. `permissions`: the set to render, made from `config`.

    `codex_hooks_ignored`: git-ignore `.codex/hooks.json` (kit-made, untracked).
    `opencode_remove`: pointers of OpenCode project settings the user chose to delete.
    """

    kit: Path
    target: Path
    tools: tuple[str, ...]
    python: str
    config: Config
    permissions: PermissionSet
    move_claude: bool = False
    codex_hooks_ignored: bool = False
    opencode_remove: tuple[str, ...] = ()


@dataclass(frozen=True)
class Gathered:
    """Whole kit files (path -> text) and the merges into shared files."""

    files: dict[str, str]
    merges: tuple[MergeResult, ...]


def priors(previous: Previous, choices: Choices, paths: set[str]) -> dict[str, PriorState]:
    """Prior state of every shared path the manifest knows, the user answered for, or is listed."""
    known = set(previous.manifest.shared) if previous.manifest else set()
    return {path: merge_prior(previous, path, choices) for path in known | set(choices.shared) | paths}


def tool_outputs(request: KitRequest, states: dict[str, PriorState], dropped: tuple[str, ...]) -> Gathered:
    """Tool configs: installed tools merge their entries, dropped tools remove theirs."""
    permissions = request.permissions
    keep = ConfigRequest(request.target, permissions, request.python, states, remove=request.opencode_remove)
    remove = ConfigRequest(request.target, permissions, request.python, states, uninstall=True)
    outputs: list[ToolOutput] = [TOOL_MERGES[tool](keep) for tool in request.tools]
    files = {str(file.path): file.content for output in outputs for file in output.files}
    merges = [merge for output in outputs for merge in output.merges]
    merges += [merge for tool in dropped for merge in TOOL_MERGES[tool](remove).merges]
    return Gathered(files, tuple(merges))


def gather(request: KitRequest, previous: Previous, choices: Choices) -> Gathered:
    """Every kit file and merge of an install or update. Raise ConfigError, MergeError, DefinitionError."""
    states = priors(previous, choices, set(INSTRUCTION_PATHS))
    tools = tool_outputs(request, states, dropped_tools(previous, request.tools))
    rendered = render_kit(request.kit, request.tools, request.config.tiers)
    vendored = vendor_files(package_folder(), request.kit / KIT_RULES)
    files = {str(file.path): file.content for file in (*rendered, *vendored)} | tools.files
    instructions = InstructionsMerge(
        request.target,
        read_kit_agents(request.kit),
        states[str(AGENTS_FILE)],
        states[str(CLAUDE_FILE)],
        request.move_claude,
    )
    gitignore = gitignore_merge(request.target, gitignore_lines(request), states[GITIGNORE_FILE])
    return Gathered(files, (*tools.merges, *instruction_merges(instructions), gitignore))


def dropped_tools(previous: Previous, tools: tuple[str, ...]) -> tuple[str, ...]:
    """Tools of the last run that this run does not install."""
    installed = previous.manifest.install.tools if previous.manifest else ()
    return tuple(tool for tool in installed if tool not in tools)


def gitignore_lines(request: KitRequest) -> tuple[str, ...]:
    """Hook state, plus `.codex/hooks.json` when the kit owns it untracked."""
    return (STATE_LINE, *((CODEX_HOOKS,) if request.codex_hooks_ignored else ()))


def gitignore_merge(target: Path, lines: tuple[str, ...], prior: PriorState) -> MergeResult:
    """The `.gitignore` block with `lines`; no lines removes it."""
    return merge_gitignore(read_project_text(target, PurePosixPath(GITIGNORE_FILE)), lines, prior)

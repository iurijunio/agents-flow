"""`uninstall`: remove what the manifest owns; keep `docs/` and the project config.

The pre-commit hook goes only when it has the kit marker; a manual line is printed to remove.
"""

from dataclasses import replace
from pathlib import Path

from agents_flow.install.commands import texts
from agents_flow.install.commands.apply_step import Output, check_dirty, confirm_and_apply
from agents_flow.install.commands.gather import INSTRUCTION_PATHS, TOOL_MERGES, gitignore_merge, priors
from agents_flow.install.commands.options import Prompter, RunOptions, RunStoppedError
from agents_flow.install.commands.plan_text import plan_lines
from agents_flow.install.instructions import AGENTS_FILE, CLAUDE_FILE, InstructionsMerge, instruction_merges
from agents_flow.install.manifest import Manifest
from agents_flow.install.merge.gitignore import GITIGNORE_FILE
from agents_flow.install.merge.result import CHOICE_KIT, MergeResult
from agents_flow.install.plan.actions import CONFLICT, Action, Plan
from agents_flow.install.plan.choices import Choices, Previous, read_previous
from agents_flow.install.plan.uninstall import build_uninstall_plan
from agents_flow.install.pre_commit import hook_place, removal_actions
from agents_flow.install.tool_config.request import ConfigRequest
from agents_flow.permissions.rules import KIT_RULES, PermissionSet, read_permissions


def removal_merges(target: Path, previous: Previous, permissions: PermissionSet) -> tuple[MergeResult, ...]:
    """Each shared file of the manifest merged with no kit entries."""
    manifest = previous.manifest
    if manifest is None:
        return ()
    states = priors(previous, Choices(), {*manifest.shared, *INSTRUCTION_PATHS})
    request = ConfigRequest(target, permissions, manifest.install.python, states, uninstall=True)
    merges = [merge for tool in manifest.install.tools for merge in TOOL_MERGES[tool](request).merges]
    instructions = InstructionsMerge(target, "", states[str(AGENTS_FILE)], states[str(CLAUDE_FILE)])
    merges += [*instruction_merges(instructions), gitignore_merge(target, (), states[GITIGNORE_FILE])]
    return tuple(merge for merge in merges if merge.path in manifest.shared)


def ask_edited(prompter: Prompter, plan: Plan) -> dict[str, str]:
    """Ask, per kit file the user edited, whether to remove it anyway (default keeps it)."""
    edited = [action.path for action in plan.of_kind(CONFLICT) if not action.pointer]
    return {
        path: CHOICE_KIT
        for path in edited
        if prompter.confirm(texts.ASK_REMOVE_EDITED.format(path=path), False)
    }


def uninstall_plan(options: RunOptions, previous: Previous, choices: dict[str, str]) -> Plan:
    """The removal plan of the installed kit. Raise RunStoppedError when nothing is installed."""
    if previous.manifest is None:
        raise RunStoppedError(texts.STOP_NOT_INSTALLED)
    merges = removal_merges(options.target, previous, read_permissions(options.kit / KIT_RULES))
    plan = build_uninstall_plan(options.target, previous, merges, choices)
    return replace(plan, actions=(*hook_removal(options.target, previous.manifest), *plan.actions))


def hook_removal(target: Path, manifest: Manifest) -> tuple[Action, ...]:
    """Remove the marked kit hook, or print the manual line to remove."""
    place = hook_place(target) if manifest.install.pre_commit else None
    return removal_actions(place, manifest.install.pre_commit) if place else ()


def run_uninstall(options: RunOptions, prompter: Prompter, out: Output) -> int:
    """Remove the kit from the target. Raise RunStoppedError or a format error."""
    previous = read_previous(options.target)
    plan = uninstall_plan(options, previous, {})
    choices = ask_edited(prompter, plan)
    if choices:
        plan = uninstall_plan(options, previous, choices)
    for line in [*plan_lines(plan), *check_dirty(options, plan)]:
        out(line)
    return confirm_and_apply(options, prompter, out, plan)

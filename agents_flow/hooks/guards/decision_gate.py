"""Decision gate (D2): push, package install, delete, migration or contract edit needs the user.

The call asks the user where the tool can; elsewhere it degrades to a block. The text tells the
agent to return DECISION_NEEDED. Shell cases come from `d2_commands`, with the command prefixes of
the vendored `rules.toml` minus the rules the project turned off (`[permissions] off`); a missing or
bad rules file logs a warning and keeps the shell-only cases. Migration paths are checked only while
a rule with edit paths remains (the kit's `schema` rule).
Edits (including Codex `apply_patch`) ask for a delete, a file under a migration folder, or a
`contract_paths` match; so does a shell command that writes such a file (`shell_writes`: redirection,
`Set-Content`, `tee`, the destination of `cp`, `sed -i`, ...), with the same text.
Sole exception: deleting a finished work file, one whose file name is a whole word in the
history file (a history line ends with it, for example `stage-2-hooks-installer.md`; D3).
With `Mode: autonomous` in an active work file, the call is denied with "park this task" instead,
so no native prompt stops the run: the run parks the task and goes on.
"""

import logging
import re
from collections.abc import Iterable
from fnmatch import fnmatch
from pathlib import PurePosixPath

from agents_flow.config.paths import HISTORY_DOC, active_work_files, is_work_file, rules_path
from agents_flow.formats.work_file import is_autonomous, read_work_lines
from agents_flow.hooks.events import Decision, EventKind, HookEvent, ToolCall, ToolKind
from agents_flow.hooks.guards.d2_commands import DELETE, CommandRules, command_rules, findings
from agents_flow.hooks.guards.shell_writes import write_targets
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.project_paths import parts, relative
from agents_flow.permissions.choices import apply_choices
from agents_flow.permissions.rules import PermissionRule, RulesError, read_permissions

LOGGER = logging.getLogger(__name__)
Rules = tuple[PermissionRule, ...] | None

MIGRATION_FOLDERS = frozenset({"migrations", "migration", "migrate"})
TEXT = "DECISION_NEEDED: {what}. Return DECISION_NEEDED to the user; do not work around this check."
PARK_TEXT = (
    "DECISION_NEEDED: {what}. Autonomous run: park this task: {what}. "
    "Mark the task parked with this reason and go on with the next task."
)


def finished_work_file(path: str, context: HookContext, event: HookEvent) -> bool:
    """True for a work file whose name is already in the history file."""
    rel = relative(path, event.cwd, context.root)
    history = context.root / HISTORY_DOC
    if not is_work_file(rel) or not history.is_file():
        return False
    name = PurePosixPath(rel).name
    pattern = rf"(?<![\w./-]){re.escape(name)}(?![\w-])|{re.escape(rel)}"
    return re.search(pattern, history.read_text(encoding="utf-8")) is not None


def deletion_allowed(paths: tuple[str, ...], context: HookContext, event: HookEvent) -> bool:
    return bool(paths) and all(finished_work_file(path, context, event) for path in paths)


def load_rules(context: HookContext) -> Rules:
    """The vendored rules the project keeps on; None when the file is missing or bad."""
    try:
        permissions = read_permissions(rules_path(context.root))
    except RulesError as error:
        LOGGER.warning("agents-flow: permission rules ignored, shell-only checks remain: %s", error)
        return None
    return apply_choices(permissions, context.config.permissions).rules


def guards_paths(rules: Rules) -> bool:
    """True when migration paths are checked: no rules file, or a rule with edit paths remains."""
    return rules is None or any(rule.claude_paths or rule.opencode_paths for rule in rules)


def shell_reason(call: ToolCall, context: HookContext, event: HookEvent) -> str:
    """What in the command needs the user, or '' when nothing does."""
    rules = load_rules(context)
    for found in findings(call.command, CommandRules() if rules is None else command_rules(rules)):
        if not (found.what == DELETE and deletion_allowed(found.targets, context, event)):
            return found.what
    return path_reason(write_targets(call.command), context, event, rules)


def is_contract(rel: str, context: HookContext) -> bool:
    """True when the path matches a `contract_paths` pattern (glob, or a folder ending in '/')."""
    patterns = context.config.contract_paths
    return any(rel.startswith(p) if p.endswith("/") else fnmatch(rel, p) for p in patterns)


def is_migration(rel: str) -> bool:
    """True for a file inside a migration folder (`migrations/`, `db/migrate/`, ...)."""
    return bool(set(parts(rel)[:-1]) & MIGRATION_FOLDERS)


def edit_reason(call: ToolCall, context: HookContext, event: HookEvent) -> str:
    """What in the edit needs the user, or '' when nothing does."""
    if call.deleted and not deletion_allowed(call.deleted, context, event):
        return "file delete"
    return path_reason(call.paths, context, event, load_rules(context))


def path_reason(paths: Iterable[str], context: HookContext, event: HookEvent, rules: Rules) -> str:
    """'migration' or 'contract change' when a written path is one, else ''. `rules` from `load_rules`."""
    rels = [relative(path, event.cwd, context.root) for path in paths]
    if any(is_migration(rel) for rel in rels) and guards_paths(rules):
        return "migration"
    if any(is_contract(rel, context) for rel in rels):
        return "contract change"
    return ""


def gate_decisions(event: HookEvent, context: HookContext) -> Decision:
    """PreToolUse handler: ask the user for D2 commands and edits."""
    call = event.call
    if event.kind is not EventKind.PRE_TOOL or call is None:
        return Decision.allow()
    if call.kind is ToolKind.SHELL:
        reason = shell_reason(call, context, event)
    elif call.kind is ToolKind.EDIT:
        reason = edit_reason(call, context, event)
    else:
        reason = ""
    if not reason:
        return Decision.allow()
    if autonomous_run(context):
        return Decision.block(PARK_TEXT.format(what=reason))
    return Decision.ask(TEXT.format(what=reason))


def autonomous_run(context: HookContext) -> bool:
    """True when an active work file has the `Mode: autonomous` line."""
    for path in active_work_files(context.root):
        lines = read_work_lines(path)
        if lines is not None and is_autonomous(lines):
            return True
    return False

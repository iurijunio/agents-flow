"""Every question and message the installer shows. The kit ships in English only."""

from agents_flow.install.plan.actions import EDITED_KEPT, KIT_TAKEN, RESTORED, UNOWNED_KEPT, USER_KEPT

# Questions
ASK_OFFER = "Add {label}?"
ASK_KEEP_TIERS = "Keep the default model tiers?"
ASK_TIER = "{tool} {tier} model"
ASK_MOVE = "CLAUDE.md has content and there is no AGENTS.md. Move it into AGENTS.md below the kit block?"
ASK_SHARED_CONFLICT = "{path} {pointer}: yours {user}, kit {kit}. Take the kit's?"
ASK_FILE_CONFLICT = "{path} differs from the kit. Take the kit's version?"
ASK_TOOLS = "No tool found. Which tools (comma list of {tools})?"
ASK_APPLY = "Apply this plan?"
ASK_REMOVE_EDITED = "{path} was edited. Remove it?"

# Plan
ACTION_LINE = "{kind:<8} {path}{key} [{tool}]{note}"
CONFLICT_KEY = " {pointer}: yours {user}, kit {kit}"
MANUAL_HEAD = "  add this by hand:"
PLAN_SUMMARY = "Plan: {summary}."
NOTHING_TO_DO = "nothing to do"
NOTES = {
    RESTORED: "restored: the kit file was missing",
    KIT_TAKEN: "takes the kit's version",
    USER_KEPT: "keeps your value",
    UNOWNED_KEPT: "keeps your file at a kit path",
    EDITED_KEPT: "keeps your edited file",
}

# Reports under the plan
WARNING = "warning: {text}"
CODEX_HOOKS_TRACKED = "{path} is tracked by git; it holds this machine's paths"
NOT_A_REPO = "not a git repository; changes cannot be reviewed with git diff"
OFFER_LABEL = "{name}: {value} - {where}"
OFFER_DECLINED = "offered, not added: {label}"
RULE_OFF = "rule off, protection lost: {id} ({reason})"
CONFLICT_KEPT = "conflict kept as yours: {path} {pointer}"
NOTHING_WRITTEN = "Nothing written."
APPLIED = "Applied: {count} files changed in {target}"

# Stops
PYTHON_TOO_OLD = "Python {needed} or newer is required; this is {current}"
STOP_NO_TOOL = "no tool chosen: pass --tools {tools}"
STOP_DIRTY = "uncommitted changes in: {paths}. Commit them or pass --force"
STOP_GIT_FAILED = "git status failed in {target}; check the repository or pass --force"
STOP_NOT_INSTALLED = "the kit is not installed here: no .agents-flow/manifest.json"
STOPPED = "Stopped: {error}"
REFUSED = "Refused: {target} is inside the agents-flow repository"

# Status
STATUS_NOT_INSTALLED = "not installed; clone {clone}"
STATUS_HEAD = "installed {installed}; clone {clone}; tools {tools}"
STATUS_CLONE_DIFFERS = "kit: the clone differs from the installed kit; run update"
STATUS_MISSING = "missing kit file: {path}"
STATUS_EDITED = "edited kit file: {path}"
STATUS_MACHINE = "machine: {error}"
STATUS_OTHER_MACHINE = "another machine: {name} differs; run update"
STATUS_MANUAL = "manual snippet missing in {path}: {pointer}"
STATUS_CONFIG = "config: {error}"
STATUS_CLEAN = "clean"
VERSION = "{version} ({commit}{dirty})"
VERSION_DIRTY = ", dirty"

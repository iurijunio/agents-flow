"""Skill script names and the command form a skill uses to run them (`scripts` and `status` keys)."""

import importlib.util
import re

SKILL_DIR_MARKER = "{skill_dir}"
SCRIPTS_FOLDER = "scripts"
SCRIPT_NAME_PATTERN = re.compile(r"[a-z][a-z0-9_]{0,63}")
ARG_CHARS = "[A-Za-z0-9_./=:-]"
SCRIPTS_PACKAGE = "agents_flow.skill_scripts"
LAUNCHER_PREFIX = re.escape(f"python {SKILL_DIR_MARKER}/{SCRIPTS_FOLDER}/")
STATUS_PATTERN = re.compile(rf"{LAUNCHER_PREFIX}({SCRIPT_NAME_PATTERN.pattern})\.py( {ARG_CHARS}+)*")
STATUS_FORM = "python {skill_dir}/scripts/<name>.py [args]"


def script_command(name: str) -> str:
    """Command that runs the launcher of script `name`, with the `{skill_dir}` marker."""
    return f"python {SKILL_DIR_MARKER}/{SCRIPTS_FOLDER}/{name}.py"


def is_script_module(name: str) -> bool:
    """True when `agents_flow/skill_scripts/<name>.py` exists, so the launcher can import it."""
    return importlib.util.find_spec(f"{SCRIPTS_PACKAGE}.{name}") is not None


def script_issue(item: object) -> str:
    """Issue of one script name, or an empty string when it is valid."""
    if not isinstance(item, str) or not SCRIPT_NAME_PATTERN.fullmatch(item):
        return f"scripts: '{item}' is not a valid script name ([a-z][a-z0-9_]*)"
    if not is_script_module(item):
        return f"scripts: '{item}' is not a module of {SCRIPTS_PACKAGE}"
    return ""


def check_scripts(value: object) -> list[str]:
    """Scripts is a list of distinct module names of `agents_flow/skill_scripts/`."""
    if not isinstance(value, list):
        return ["scripts: must be a list of script names"]
    issues = [script_issue(item) for item in value]
    issues = [issue for issue in issues if issue]
    if len(set(map(str, value))) != len(value):
        issues.append("scripts: names must be distinct")
    return issues


def check_status(value: object, scripts: object) -> list[str]:
    """Status is one command that runs a script of this skill: `python {skill_dir}/scripts/<name>.py`."""
    found = STATUS_PATTERN.fullmatch(value) if isinstance(value, str) else None
    if found is None:
        return [f"status: must be one line '{STATUS_FORM}', args of {ARG_CHARS}"]
    if not isinstance(scripts, list) or found.group(1) not in scripts:
        return [f"status: script '{found.group(1)}' is not listed in scripts"]
    return []

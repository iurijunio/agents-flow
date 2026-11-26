"""Record that this session asked for an autonomous run; the autonomous Stop check reads it.

The session asks when the user prompt names the skill (`/autonomous`, `$autonomous`,
`@autonomous`), or when the session loads the skill: a skill call for it (Claude `Skill`,
OpenCode `skill`), or a read of `<...>/skills/autonomous/SKILL.md` by the read tool or a shell
command (Codex reads the skill file). Calls of a named subagent do not count; a tool that does
not name the agent (None) counts as the main agent. The flag lives under `AUTONOMOUS_REQUESTED_KEY`.
"""

import re

from agents_flow.hooks.context.work_file import AUTONOMOUS_SKILL
from agents_flow.hooks.events import MAIN_AGENT, Decision, EventKind, HookEvent, ToolCall, ToolKind
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.state import AUTONOMOUS_REQUESTED_KEY

SKILL_MENTION = re.compile(rf"(?<![\w/.$@-])[/$@]{AUTONOMOUS_SKILL}(?![\w-])")
SKILL_FILE = re.compile(rf"(?:^|[/\s'\"])skills/{AUTONOMOUS_SKILL}/skill\.md", re.IGNORECASE)


def names_skill(prompt: str) -> bool:
    """True when the prompt calls the skill with a tool's skill prefix."""
    return bool(SKILL_MENTION.search(prompt))


def reads_skill_file(text: str) -> bool:
    """True when a path or command text names the skill file (any slash style, any case)."""
    return bool(SKILL_FILE.search(text.replace("\\", "/")))


def loads_skill(call: ToolCall) -> bool:
    """True when the tool call loads the skill."""
    if call.kind is ToolKind.SKILL:
        return call.skill == AUTONOMOUS_SKILL
    if call.kind is ToolKind.READ:
        return any(reads_skill_file(path) for path in call.paths)
    return call.kind is ToolKind.SHELL and reads_skill_file(call.command)


def record_request(event: HookEvent, context: HookContext) -> Decision:
    """Set the flag on a prompt that names the skill or a call that loads it; always allow."""
    if event.kind is EventKind.PROMPT:
        asked = names_skill(event.text)
    else:
        from_main = event.agent is None or event.agent == MAIN_AGENT
        asked = from_main and event.call is not None and loads_skill(event.call)
    if asked:
        context.state.set(AUTONOMOUS_REQUESTED_KEY, True)
    return Decision.allow()

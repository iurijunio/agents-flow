"""Neutral hook event and decision. Hook logic reads and returns only these types.

Adapters in `agents_flow/hooks/adapters/` turn each tool's payload into a `HookEvent` and a
`Decision` back into that tool's output.
"""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class EventKind(StrEnum):
    """When the hook fires."""

    PRE_TOOL = "pre_tool"
    POST_TOOL = "post_tool"
    STOP = "stop"
    SUBAGENT_STOP = "subagent_stop"
    SESSION_START = "session_start"
    PRE_COMPACT = "pre_compact"
    PROMPT = "prompt"
    SUBAGENT_START = "subagent_start"
    MODEL_REQUEST = "model_request"


class ToolKind(StrEnum):
    """What a tool call does, independent of the tool's own name for it."""

    SHELL = "shell"
    READ = "read"
    EDIT = "edit"
    SEARCH = "search"
    SUBAGENT = "subagent"
    SKILL = "skill"
    OTHER = "other"


MAIN_AGENT = ""
CLAUDE = "claude"
CODEX = "codex"
OPENCODE = "opencode"
"""Tool names: the runner argument and the `HookEvent.tool` values."""


@dataclass(frozen=True)
class ToolCall:
    """One tool call. Fields that do not apply to the call stay empty.

    `ranged` is true when a read asks for a line range. `prompt` and `subagent` are the brief and
    the agent type of a subagent call. `output` and `failed` are set after the call ran;
    `failed` is None when the tool does not say. `deleted` lists the paths an edit deletes.
    `skill` is the name of the skill a skill call loads. `content` is the whole text a write
    leaves; `old_text` and `new_text` are the replacement of an edit. The three are filled before
    the call runs, so a pre-tool hook can check the text the tool would write.
    """

    kind: ToolKind
    name: str
    command: str = ""
    paths: tuple[str, ...] = ()
    ranged: bool = False
    prompt: str = ""
    subagent: str = ""
    output: str = ""
    failed: bool | None = None
    deleted: tuple[str, ...] = ()
    skill: str = ""
    content: str = ""
    old_text: str = ""
    new_text: str = ""


@dataclass(frozen=True)
class HookEvent:
    """One hook call.

    `agent` is the agent that acts: MAIN_AGENT, a subagent type, or None when the tool does not
    say. `text` is the user prompt (PROMPT) or the last assistant message (STOP, SUBAGENT_STOP).
    `repeated` is true when the agent already continues because of a stop hook.
    `detail` is the session start source or the compaction trigger.
    `agent_id` names one subagent run (SUBAGENT_START, SUBAGENT_STOP) when the tool gives it.
    `tokens` is the token count of one model request (MODEL_REQUEST), 0 when unknown.
    `tool` is the adapter name the runner was called with (`claude`, `codex`, `opencode`), so a
    handler can respect what a tool does natively; '' when unknown.
    """

    kind: EventKind
    session_id: str
    cwd: Path
    agent: str | None = MAIN_AGENT
    call: ToolCall | None = None
    text: str = ""
    repeated: bool = False
    detail: str = ""
    transcript: Path | None = None
    agent_id: str = ""
    tokens: int = 0
    tool: str = ""


class Action(StrEnum):
    """What the hook asks the tool to do."""

    ALLOW = "allow"
    BLOCK = "block"
    ASK = "ask"
    INJECT = "inject"
    REWRITE = "rewrite"
    REPLACE_OUTPUT = "replace_output"
    APPEND_PROMPT = "append_prompt"


@dataclass(frozen=True)
class Decision:
    """The hook's answer. `text` is the reason, the injected text or the new output.

    `command` is the new shell command of a REWRITE. APPEND_PROMPT adds `text` to the user
    prompt; a tool that cannot do that blocks the prompt with `text` as the reason.
    `remember` holds session state (key, value) pairs that the runner saves only when an INJECT
    reaches the agent, so a handler can record what it injected.
    """

    action: Action = Action.ALLOW
    text: str = ""
    command: str = ""
    remember: tuple[tuple[str, object], ...] = ()

    @classmethod
    def allow(cls) -> "Decision":
        return cls()

    @classmethod
    def block(cls, reason: str) -> "Decision":
        return cls(Action.BLOCK, reason)

    @classmethod
    def ask(cls, reason: str) -> "Decision":
        return cls(Action.ASK, reason)

    @classmethod
    def inject(cls, text: str, remember: tuple[tuple[str, object], ...] = ()) -> "Decision":
        return cls(Action.INJECT, text, remember=remember)

    @classmethod
    def rewrite(cls, command: str) -> "Decision":
        return cls(Action.REWRITE, command=command)

    @classmethod
    def replace_output(cls, text: str) -> "Decision":
        return cls(Action.REPLACE_OUTPUT, text)

    @classmethod
    def append_prompt(cls, text: str) -> "Decision":
        return cls(Action.APPEND_PROMPT, text)

"""Hook test helpers: payloads copied from each tool's hook docs, and neutral events."""

import json
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest

from agents_flow.config.paths import rules_path
from agents_flow.hooks.events import EventKind, HookEvent, ToolCall, ToolKind

PAYLOADS = Path(__file__).parent.parent / "fixtures" / "hooks"
RULES_FIXTURE = Path(__file__).parent.parent / "fixtures" / "permissions" / "rules.toml"


@pytest.fixture
def payload() -> Callable[[str, str], dict]:
    """Return a function that loads `fixtures/hooks/<tool>/<name>.json`."""

    def load(tool: str, name: str) -> dict:
        return json.loads((PAYLOADS / tool / f"{name}.json").read_text(encoding="utf-8"))

    return load


@pytest.fixture
def shell_event(tmp_path: Path) -> Callable[..., HookEvent]:
    """Return a factory for a PreToolUse shell event inside `tmp_path`."""

    def build(kind: EventKind = EventKind.PRE_TOOL, tool: ToolKind = ToolKind.SHELL) -> HookEvent:
        call = ToolCall(kind=tool, name="Bash", command="git push")
        return HookEvent(kind=kind, session_id="s1", cwd=tmp_path, call=call)

    return build


@pytest.fixture
def vendored_rules(tmp_path: Path) -> Path:
    """Copy the fixture permission rules to where the installer vendors them in `tmp_path`."""
    target = rules_path(tmp_path)
    target.parent.mkdir(parents=True)
    shutil.copyfile(RULES_FIXTURE, target)
    return target

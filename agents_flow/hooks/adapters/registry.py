"""Adapters by tool name, the argument the runner receives."""

from agents_flow.hooks.adapters import claude, codex, opencode
from agents_flow.hooks.adapters.contract import Adapter
from agents_flow.hooks.events import CLAUDE, CODEX, OPENCODE

ADAPTERS: dict[str, Adapter] = {
    CLAUDE: claude.ADAPTER,
    CODEX: codex.ADAPTER,
    OPENCODE: opencode.ADAPTER,
}

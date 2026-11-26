"""Adapters by tool name, the argument the runner receives."""

from agents_flow.hooks.adapters import claude, codex, opencode
from agents_flow.hooks.adapters.contract import Adapter

ADAPTERS: dict[str, Adapter] = {
    "claude": claude.ADAPTER,
    "codex": codex.ADAPTER,
    "opencode": opencode.ADAPTER,
}

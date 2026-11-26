"""What every tool adapter provides, and safe readers for payload fields."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from agents_flow.hooks.events import Action, Decision, EventKind, HookEvent


class PayloadError(ValueError):
    """The payload is not what the tool documents."""


@dataclass(frozen=True)
class HookOutput:
    """What the runner writes to stdout, and its exit code."""

    stdout: str = ""
    exit_code: int = 0


@dataclass(frozen=True)
class Adapter:
    """One tool: payload to event, decision to output, and the actions it supports per event.

    `parse` returns None for an event the kit does not handle.
    """

    parse: Callable[[dict], HookEvent | None]
    render: Callable[[HookEvent, Decision, dict], HookOutput]
    supported: Mapping[EventKind, frozenset[Action]]


def require_object(payload: object) -> dict:
    """Return the payload if it is a JSON object."""
    if not isinstance(payload, dict):
        raise PayloadError("payload must be a JSON object")
    return payload


def require_text(payload: Mapping, key: str) -> str:
    """Return a required non-empty string field."""
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise PayloadError(f"payload field '{key}' must be a non-empty string")
    return value


def text(payload: Mapping, key: str) -> str:
    """Return a string field, or '' when it is missing or not a string."""
    value = payload.get(key)
    return value if isinstance(value, str) else ""


def mapping(payload: Mapping, key: str) -> dict:
    """Return an object field, or {} when it is missing or not an object."""
    value = payload.get(key)
    return value if isinstance(value, dict) else {}


def optional_path(payload: Mapping, key: str) -> Path | None:
    """Return a path field, or None when it is missing."""
    value = text(payload, key)
    return Path(value) if value else None


def response_text(response: object) -> str:
    """Flatten a tool response to text: a string, or the stdout/stderr/output fields of an object."""
    if isinstance(response, str):
        return response
    if not isinstance(response, dict):
        return ""
    parts = [response[key] for key in ("stdout", "stderr", "output") if isinstance(response.get(key), str)]
    return "\n".join(part for part in parts if part)


def token_count(usage: object) -> int:
    """Tokens of one model request: an int, or `total_tokens`, else input plus output. 0 if unknown.

    Codex documents `token_usage` without its keys, so this reads it best effort.
    """
    if isinstance(usage, int) and not isinstance(usage, bool):
        return max(usage, 0)
    if not isinstance(usage, dict):
        return 0
    total = usage.get("total_tokens")
    if isinstance(total, int) and not isinstance(total, bool):
        return max(total, 0)
    parts = [usage.get(key) for key in ("input_tokens", "output_tokens")]
    return sum(part for part in parts if isinstance(part, int) and not isinstance(part, bool) and part > 0)

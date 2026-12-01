"""Hook entry point: payload on stdin, tool argument picks the adapter, output on stdout.

Usage: `python -m agents_flow.hooks.runner <claude|codex|opencode>`. A hook that cannot read its
payload or config logs one line to stderr and allows the call. `--worker` serves many hooks from
one process instead (see `worker.py`).
"""

import argparse
import json
import logging
import sys
from dataclasses import replace
from typing import BinaryIO

from agents_flow.config.model import ConfigError
from agents_flow.config.paths import find_project_root, state_folder
from agents_flow.config.store import read_config
from agents_flow.hooks.adapters.contract import Adapter, HookOutput, PayloadError
from agents_flow.hooks.adapters.registry import ADAPTERS
from agents_flow.hooks.events import HookEvent
from agents_flow.hooks.fallback import degrade
from agents_flow.hooks.handlers import HandlerMap, HookContext, dispatch, remember_delivered
from agents_flow.hooks.registry import HANDLERS
from agents_flow.hooks.state import SessionState
from agents_flow.hooks.worker import serve

LOGGER = logging.getLogger(__name__)


def load_context(event: HookEvent) -> HookContext:
    """Project root, config and session state for the event. Raise ConfigError on a bad config."""
    root = find_project_root(event.cwd)
    return HookContext(root, read_config(root), SessionState.load(state_folder(root), event.session_id))


def handle(adapter: Adapter, event: HookEvent, payload: dict, handlers: HandlerMap = HANDLERS) -> HookOutput:
    """Dispatch the event, degrade it to what the tool can express, save the state, render it."""
    try:
        context = load_context(event)
    except ConfigError as error:
        LOGGER.warning("agents-flow: config ignored, hook allows the call: %s", error)
        return HookOutput()
    decision = dispatch(event, context, handlers)
    decision = degrade(event, decision, adapter.supported.get(event.kind, frozenset()))
    remember_delivered(decision, context.state)
    try:
        context.state.save()
    except OSError as error:
        LOGGER.warning("agents-flow: hook state not saved: %s", error)
    return adapter.render(event, decision, payload)


def run(tool: str, raw: bytes, handlers: HandlerMap = HANDLERS) -> HookOutput:
    """Turn one raw payload into the tool's hook output."""
    adapter = ADAPTERS[tool]
    try:
        payload = json.loads(raw.decode("utf-8-sig"))
        event = adapter.parse(payload)
    except (UnicodeDecodeError, json.JSONDecodeError, PayloadError) as error:
        LOGGER.warning("agents-flow: %s hook payload ignored: %s", tool, error)
        return HookOutput()
    if event is None:
        return HookOutput()
    return handle(adapter, replace(event, tool=tool), payload, handlers)


def main(argv: list[str] | None = None, stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> int:
    """Read stdin, write the hook output, return its exit code. `--worker` serves requests until EOF."""
    parser = argparse.ArgumentParser(description="Run agents-flow hooks for one tool.")
    parser.add_argument("tool", nargs="?", choices=sorted(ADAPTERS))
    parser.add_argument("--worker", action="store_true", help="serve newline-delimited requests until EOF")
    args = parser.parse_args(argv)
    source, target = stdin or sys.stdin.buffer, stdout or sys.stdout.buffer
    if args.worker:
        return serve(source, target, run)
    if args.tool is None:
        parser.error("the tool is required without --worker")
    output = run(args.tool, source.read())
    target.write(output.stdout.encode("utf-8"))
    target.flush()
    return output.exit_code


if __name__ == "__main__":
    sys.exit(main())

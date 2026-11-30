"""Subagent checks: the quality gate on the code files a subagent changed, before its return.

SubagentStart records the sha256 of each changed code file. SubagentStop checks the files that
are new or changed since then; when the start was not recorded it checks every changed code file.
Runs live in one state map (run -> start fingerprint and block count), capped at MAX_RUNS entries.
"""

import hashlib
from pathlib import Path

from agents_flow.hooks.checks.quality_cap import capped_step
from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.quality.gate_entry import changed_code_paths, gate_report
from agents_flow.hooks.state import SessionState
from agents_flow.hooks.tracking.subagents import run_key

RUNS_KEY = "quality_subagent_runs"
START = "start"
BLOCKS = "blocks"
MAX_RUNS = 20


def file_digest(path: Path) -> str:
    """sha256 of the file bytes; empty when the file is missing or unreadable."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:  # swallow: a deleted or locked file has no content to compare
        return ""


def fingerprint(root: Path) -> dict[str, str]:
    """Changed code file -> sha256 of its content."""
    return {path: file_digest(root / path) for path in changed_code_paths(root)}


def read_runs(state: SessionState) -> dict[str, dict]:
    """The run map; a corrupt value counts as empty."""
    runs = state.get(RUNS_KEY, {})
    if not isinstance(runs, dict):
        return {}
    return {key: value for key, value in runs.items() if isinstance(value, dict)}


def with_run(runs: dict[str, dict], run: str, record: dict) -> dict[str, dict]:
    """The map with `run` set last; the oldest runs drop beyond MAX_RUNS."""
    updated = {key: value for key, value in runs.items() if key != run}
    updated[run] = record
    return dict(list(updated.items())[-MAX_RUNS:])


def record_changed(event: HookEvent, context: HookContext) -> Decision:
    """SubagentStart handler: remember the changed code files and their content."""
    if context.config.quality.enabled:
        record = {START: fingerprint(context.root), BLOCKS: 0}
        context.state.set(RUNS_KEY, with_run(read_runs(context.state), run_key(event), record))
    return Decision.allow()


def changed_since(start: object, now: dict[str, str]) -> list[str]:
    """Files new or changed since the start fingerprint; all of them without one."""
    if not isinstance(start, dict):
        return list(now)
    return [path for path, digest in now.items() if start.get(path) != digest]


def check_subagent_quality(event: HookEvent, context: HookContext) -> Decision:
    """SubagentStop check: block the return on findings in the files it changed, at most twice."""
    if not context.config.quality.enabled:
        return Decision.allow()
    runs, run = read_runs(context.state), run_key(event)
    record = runs.get(run, {})
    paths = changed_since(record.get(START), fingerprint(context.root))
    report = gate_report(context.root, context.config, paths)
    count = record.get(BLOCKS, 0)
    step = capped_step(count if isinstance(count, int) else 0, report)
    context.state.set(RUNS_KEY, with_run(runs, run, {**record, BLOCKS: step.count}))
    return step.decision

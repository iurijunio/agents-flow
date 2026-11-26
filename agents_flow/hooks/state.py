"""Per-session hook state: one JSON file per session in `.agents-flow/state/`.

Hooks of one session can run at the same time. `save` takes a lock file, re-reads the file and
writes only the keys this process changed, so parallel hooks do not drop each other's updates.
"""

import contextlib
import hashlib
import json
import logging
import os
import re
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path

STATE_FORMAT = 1
SAFE_NAME = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,127}")
LOCK_WAIT_SECONDS = 2.0
LOCK_POLL_SECONDS = 0.02
LOGGER = logging.getLogger(__name__)
TOKENS_USED_KEY = "tokens_used"
"""Shared state key: tokens of the session's model requests (int)."""
ACTIVE_SUBAGENTS_KEY = "active_subagents"
"""Shared state key: run key -> agent type of the subagents that run now."""
AUTONOMOUS_REQUESTED_KEY = "autonomous_requested"
"""Shared state key: true once this session asked for an autonomous run (bool)."""


class StateLockError(OSError):
    """Another hook held the state lock for too long."""


def state_file(folder: Path, session_id: str) -> Path:
    """File for one session. Unsafe session ids become a hash."""
    name = session_id if SAFE_NAME.fullmatch(session_id) else hashlib.sha256(session_id.encode()).hexdigest()
    return folder / f"{name}.json"


def read_values(path: Path) -> dict[str, object]:
    """Load saved values. A missing, corrupt or foreign file gives an empty state."""
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        LOGGER.warning("agents-flow: hook state %s unreadable, starting empty: %s", path, error)
        return {}
    values = data.get("values") if isinstance(data, dict) else None
    if not isinstance(values, dict) or data.get("format") != STATE_FORMAT:
        LOGGER.warning("agents-flow: hook state %s has an unknown format, starting empty", path)
        return {}
    return values


@contextlib.contextmanager
def locked(path: Path) -> Iterator[None]:
    """Hold `<path>.lock` while the block runs. Raise StateLockError after LOCK_WAIT_SECONDS."""
    lock = path.with_name(path.name + ".lock")
    deadline = time.monotonic() + LOCK_WAIT_SECONDS
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except FileExistsError as error:
            if time.monotonic() > deadline:
                raise StateLockError(f"state lock {lock} is held") from error
            time.sleep(LOCK_POLL_SECONDS)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def write_values(path: Path, values: dict[str, object]) -> None:
    """Replace the file atomically through a uniquely named temporary file."""
    text = json.dumps({"format": STATE_FORMAT, "values": values}, sort_keys=True)
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.stem, suffix=".partial")
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.replace(temporary, path)


class SessionState:
    """Key/value state of one session. Values must be JSON-serializable."""

    def __init__(self, path: Path, values: dict[str, object]) -> None:
        self.path = path
        self.values = values
        self.dirty: set[str] = set()

    @classmethod
    def load(cls, folder: Path, session_id: str) -> "SessionState":
        path = state_file(folder, session_id)
        return cls(path, read_values(path))

    @property
    def changed(self) -> bool:
        return bool(self.dirty)

    def get(self, key: str, default: object = None) -> object:
        return self.values.get(key, default)

    def set(self, key: str, value: object) -> None:
        if self.values.get(key, object()) != value:
            self.values[key] = value
            self.dirty.add(key)

    def save(self) -> None:
        """Merge the changed keys into the current file under the lock."""
        if not self.dirty:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with locked(self.path):
            current = read_values(self.path)
            current.update({key: self.values[key] for key in self.dirty})
            write_values(self.path, current)
        self.values = current
        self.dirty.clear()


def read_tokens_used(state: SessionState) -> int | None:
    """Recorded token total of the session, or None when none or corrupt."""
    value = state.get(TOKENS_USED_KEY)
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def read_active_runs(state: SessionState) -> dict[str, str]:
    """Run key -> agent type of the active subagents. A corrupt value counts as none."""
    value = state.get(ACTIVE_SUBAGENTS_KEY, {})
    if not isinstance(value, dict):
        return {}
    return {key: kind for key, kind in value.items() if isinstance(kind, str)}


def active_subagents(state: SessionState) -> tuple[str, ...]:
    """Sorted agent types of the active subagents; one entry per run."""
    return tuple(sorted(read_active_runs(state).values()))


def read_autonomous_requested(state: SessionState) -> bool:
    """True when this session asked for an autonomous run; a corrupt value counts as no."""
    return state.get(AUTONOMOUS_REQUESTED_KEY) is True

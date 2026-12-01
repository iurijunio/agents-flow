"""Hook worker: one long-lived runner that serves many hooks over stdin and stdout.

Usage: `python -m agents_flow.hooks.runner --worker`. It saves the Python start and import cost of
one process per hook. Transport is newline-delimited JSON, one line per message:
    request:  {"id": str, "tool": "claude" | "codex" | "opencode", "payload": <raw hook JSON text>}
    response: {"id": str, "reply": <what the single-shot runner prints for that payload>}
Requests are served in order. A malformed request or a hook that raises gets an empty reply (allow)
and the worker keeps serving. Logs go to stderr; anything a hook prints is sent there too, so
stdout carries only responses. End of stdin stops the worker with exit code 0.
"""

import contextlib
import json
import logging
import sys
from collections.abc import Callable
from typing import BinaryIO

from agents_flow.hooks.adapters.contract import HookOutput
from agents_flow.hooks.adapters.registry import ADAPTERS

LOGGER = logging.getLogger(__name__)
NO_ID = ""

Runner = Callable[[str, bytes], HookOutput]


class RequestError(ValueError):
    """A request line that is not a valid worker request."""


def read_request(line: bytes) -> tuple[str, str, str]:
    """The id, tool and raw payload of one request line. Raise RequestError when it is invalid."""
    try:
        request = json.loads(line.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RequestError(f"not JSON: {error}") from error
    if not isinstance(request, dict) or not isinstance(request.get("id"), str):
        raise RequestError("a request needs a string 'id'")
    tool, payload = request.get("tool"), request.get("payload")
    if tool not in ADAPTERS or not isinstance(payload, str):
        raise RequestError(f"request {request['id']!r} needs a known 'tool' and a string 'payload'")
    return request["id"], tool, payload


def request_id(line: bytes) -> str:
    """The id of a request line when it can be read, else NO_ID."""
    with contextlib.suppress(UnicodeDecodeError, json.JSONDecodeError):
        request = json.loads(line.decode("utf-8-sig"))
        if isinstance(request, dict) and isinstance(request.get("id"), str):
            return request["id"]
    return NO_ID


def respond(line: bytes, run: Runner) -> str:
    """The response line (without newline) for one request line. Never raises."""
    try:
        ident, tool, payload = read_request(line)
    except RequestError as error:
        LOGGER.warning("agents-flow: worker request ignored: %s", error)
        return json.dumps({"id": request_id(line), "reply": ""})
    try:
        reply = run(tool, payload.encode("utf-8", errors="replace")).stdout
    except Exception:  # swallow: logged; one broken hook must not stop the worker
        LOGGER.exception("agents-flow: worker request %r failed; it allows the call", ident)
        reply = ""
    return json.dumps({"id": ident, "reply": reply})


def serve(stdin: BinaryIO, stdout: BinaryIO, run: Runner) -> int:
    """Answer each request line until end of input; return the exit code."""
    with contextlib.redirect_stdout(sys.stderr):
        for line in iter(stdin.readline, b""):
            if not line.strip():
                continue
            stdout.write(respond(line, run).encode("utf-8") + b"\n")
            stdout.flush()
    return 0

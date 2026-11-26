"""Read guard: a whole-file read of a generated or large file is blocked with a hint.

Covers read tools and, because Codex has no read tool, shell reads with `cat`, `type` and
`Get-Content`. A read with a line range, or a shell read piped into another command, passes.
"""

from pathlib import PurePosixPath

from agents_flow.hooks.events import Decision, EventKind, HookEvent, ToolCall, ToolKind
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.project_paths import absolute, parts, relative
from agents_flow.hooks.shell_words import operands, pipelines

SIZE_CAP_BYTES = 100_000
LOCKFILES = frozenset(
    {"package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb"}
    | {"poetry.lock", "uv.lock", "Pipfile.lock", "Cargo.lock", "Gemfile.lock", "composer.lock", "go.sum"}
)
GENERATED_SUFFIXES = (".min.js", ".min.css", ".map")
GENERATED_FOLDERS = frozenset({"dist", "build", "node_modules", "coverage"})
SHELL_READERS = frozenset({"cat", "type", "get-content", "gc"})
RANGE_FLAGS = frozenset({"-totalcount", "-head", "-first", "-tail", "-last"})
HINT = "Read blocked: {path} is {why}. Search it, or read a line range."


def generated(rel: str) -> bool:
    """True for a lockfile, a minified or map file, or a file inside a build output folder."""
    name = PurePosixPath(rel).name
    folders = set(parts(rel)[:-1])
    return name in LOCKFILES or name.endswith(GENERATED_SUFFIXES) or bool(folders & GENERATED_FOLDERS)


def too_large(path: str, event: HookEvent) -> bool:
    """True when the file exists and is over SIZE_CAP_BYTES."""
    full = absolute(path, event.cwd)
    try:
        return full.is_file() and full.stat().st_size > SIZE_CAP_BYTES
    except OSError:  # swallow: an unreadable file cannot be read whole either
        return False


def refusal(paths: list[str], event: HookEvent, context: HookContext) -> Decision:
    """Block on the first generated or large path; allow when there is none."""
    for path in paths:
        rel = relative(path, event.cwd, context.root)
        if generated(rel):
            return Decision.block(HINT.format(path=rel, why="a generated file"))
        if too_large(path, event):
            return Decision.block(HINT.format(path=rel, why=f"over {SIZE_CAP_BYTES} bytes"))
    return Decision.allow()


def shell_reads(call: ToolCall) -> list[str]:
    """Paths a shell command reads whole: a reader that is the only stage of its pipeline."""
    paths: list[str] = []
    for pipeline in pipelines(call.command):
        stage = pipeline[0]
        flags = {word.lower() for word in stage if word.startswith("-")}
        if len(pipeline) == 1 and stage[0].lower() in SHELL_READERS and not flags & RANGE_FLAGS:
            paths.extend(operands(stage))
    return paths


def guard_reads(event: HookEvent, context: HookContext) -> Decision:
    """PreToolUse handler: block whole reads of generated or large files."""
    call = event.call
    if event.kind is not EventKind.PRE_TOOL or call is None:
        return Decision.allow()
    if call.kind is ToolKind.READ and not call.ranged:
        return refusal(list(call.paths), event, context)
    if call.kind is ToolKind.SHELL:
        return refusal(shell_reads(call), event, context)
    return Decision.allow()

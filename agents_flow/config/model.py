"""Per-project config: the validated form of `.agents-flow/config.toml`, with its defaults."""

from dataclasses import dataclass, field

FORMAT_VERSION = 1
TOOLS = ("claude", "codex", "opencode")
TIER_NAMES = ("fast", "default", "strong")
DEFAULT_SESSION_TOKEN_LIMIT = 250_000
DEFAULT_AGENTS_MD_LINE_CAP = 80
DEFAULT_ENVELOPE_CHAR_CAP = 1500
DEFAULT_RESPONSE_CHAR_CAP = 2000
DEFAULT_FILTER_LINE_CAP = 60
DEFAULT_SEARCH_LINE_CAP = 50
DEFAULT_FILE_LINES = 500
DEFAULT_FUNCTION_LINES = 40
DEFAULT_TEST_FUNCTION_LINES = 60
DEFAULT_PARAMS = 5
DEFAULT_TEST_PATTERNS = (
    r"\bpytest\b",
    r"\b(npm|pnpm|yarn|bun) (run )?test\b",
    r"\bgo test\b",
    r"\bcargo test\b",
    r"\b(vitest|jest)\b",
)
DEFAULT_TIERS = {
    "claude": {"fast": "haiku", "default": "sonnet", "strong": "opus"},
    "codex": {},
    "opencode": {},
}


def default_tiers() -> dict[str, dict[str, str]]:
    """A fresh copy of the default tier-to-model map, one table per tool."""
    return {tool: dict(models) for tool, models in DEFAULT_TIERS.items()}


@dataclass(frozen=True)
class PermissionChoices:
    """`[permissions]`: rule ids not rendered nor checked (`off`), and secret globs added or excepted."""

    off: tuple[str, ...] = ()
    secrets_add: tuple[str, ...] = ()
    secrets_except: tuple[str, ...] = ()


@dataclass(frozen=True)
class QualityConfig:
    """`[quality]`: the gate switch, its limits, the English rule and the rule ids turned off.

    `before_write` checks the text a write or edit would leave, before the tool runs, so a
    violation never reaches the disk.
    """

    enabled: bool = True
    before_write: bool = True
    file_lines: int = DEFAULT_FILE_LINES
    function_lines: int = DEFAULT_FUNCTION_LINES
    test_function_lines: int = DEFAULT_TEST_FUNCTION_LINES
    params: int = DEFAULT_PARAMS
    english: bool = False
    off: tuple[str, ...] = ("private-use", "import-alias")


@dataclass(frozen=True)
class Config:
    """Settings the renderer and the hooks read. Every field has a default.

    `tiers` maps tool -> tier name -> model id; a missing tier means "inherit the parent model".
    `test_patterns` are regular expressions searched in a shell command.
    `format_commands` and `lint_commands` map a file extension (no dot) to a command line with a
    `{path}` placeholder. `lint_stdin_commands` maps an extension to a command that reads the text
    from standard input, so the gate can check a write before it lands.
    Hook caps: `envelope_char_cap` (subagent return), `response_char_cap` (main agent final
    message), `filter_line_cap` (shell output kept as is), `search_line_cap` (search lines shown).
    """

    tiers: dict[str, dict[str, str]] = field(default_factory=default_tiers)
    session_token_limit: int = DEFAULT_SESSION_TOKEN_LIMIT
    test_patterns: tuple[str, ...] = DEFAULT_TEST_PATTERNS
    format_commands: dict[str, str] = field(default_factory=dict)
    lint_commands: dict[str, str] = field(default_factory=dict)
    lint_stdin_commands: dict[str, str] = field(default_factory=dict)
    contract_paths: tuple[str, ...] = ()
    agents_md_line_cap: int = DEFAULT_AGENTS_MD_LINE_CAP
    envelope_char_cap: int = DEFAULT_ENVELOPE_CHAR_CAP
    response_char_cap: int = DEFAULT_RESPONSE_CHAR_CAP
    filter_line_cap: int = DEFAULT_FILTER_LINE_CAP
    search_line_cap: int = DEFAULT_SEARCH_LINE_CAP
    permissions: PermissionChoices = field(default_factory=PermissionChoices)
    quality: QualityConfig = field(default_factory=QualityConfig)


class ConfigError(Exception):
    """The config file breaks the format. `key` is the dotted key at fault; `line` its 1-based line."""

    def __init__(self, message: str, key: str = "", line: int | None = None) -> None:
        super().__init__(f"line {line}: {message}" if line else message)
        self.message = message
        self.key = key
        self.line = line

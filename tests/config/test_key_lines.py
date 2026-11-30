import pytest

from agents_flow.config.key_lines import key_line, located
from agents_flow.config.model import ConfigError

TEXT = """format_version = 1
session_token_limit = 0

[tiers.claude]
default = "opus"

[ "permissions" ]
off = ["force-push"]
lint.py = "ruff"
"""


@pytest.mark.parametrize(
    ("key", "line"),
    [
        ("session_token_limit", 2),
        ("tiers.claude", 4),
        ("tiers.claude.default", 5),
        ("tiers.claude.huge", 4),
        ("permissions.off", 8),
        ("permissions.lint.py", 9),
        ("permissions.secrets_add", 7),
        ("colour", None),
    ],
)
def test_key_line(key, line):
    assert key_line(TEXT, key) == line


def test_located_adds_the_line_to_the_message():
    error = located(ConfigError("bad", "permissions.off"), TEXT)
    assert (error.line, str(error)) == (8, "line 8: bad")


@pytest.mark.parametrize(
    "error", [ConfigError("no key"), ConfigError("known", "colour"), ConfigError("x", "a", 3)]
)
def test_located_keeps_an_error_it_cannot_place(error):
    assert located(error, TEXT) is error

import pytest

from agents_flow.config.model import DEFAULT_TEST_PATTERNS, Config
from agents_flow.install.approved_commands import approved_commands, command_prefix, literal_command


def test_prefix_stops_at_the_path_placeholder():
    assert command_prefix("ruff check {path}") == "ruff check"
    assert command_prefix("eslint  --fix") == "eslint --fix"
    assert command_prefix("{path}") == ""


@pytest.mark.parametrize(
    ("pattern", "command"),
    [
        (r"\bmake test\b", "make test"),
        (r"\bmake\ test\b", "make test"),
        (r"\bnpm\ run\ test:unit\b", "npm run test:unit"),
        (r"\b\./gradlew test\b", "./gradlew test"),
        (r"\b(npm|pnpm) test\b", ""),
        (r"\bpy.*test\b", ""),
        (r"make test", ""),
        (r"\b\b", ""),
    ],
)
def test_only_literal_test_patterns_give_a_command(pattern, command):
    assert literal_command(pattern) == command


def test_approved_commands_skip_defaults_and_repeats():
    config = Config(
        test_patterns=(*DEFAULT_TEST_PATTERNS, r"\bmake\ test\b"),
        lint_commands={"py": "ruff check {path}", "pyi": "ruff check {path}", "x": "{path}"},
    )
    assert approved_commands(config) == ("make test", "ruff check")
    assert approved_commands(Config()) == ()

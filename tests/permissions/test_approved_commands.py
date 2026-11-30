from agents_flow.config.model import DEFAULT_TEST_PATTERNS, Config
from agents_flow.config.test_patterns import to_pattern
from agents_flow.permissions.approved_commands import approved_commands, command_prefix


def test_prefix_stops_at_the_path_placeholder():
    assert command_prefix("ruff check {path}") == "ruff check"
    assert command_prefix("eslint  --fix") == "eslint --fix"
    assert command_prefix("{path}") == ""


def test_approved_commands_skip_defaults_and_repeats():
    config = Config(
        test_patterns=(*DEFAULT_TEST_PATTERNS, to_pattern("make test")),
        lint_commands={"py": "ruff check {path}", "pyi": "ruff check {path}", "x": "{path}"},
    )
    assert approved_commands(config) == ("make test", "ruff check")
    assert approved_commands(Config()) == ()

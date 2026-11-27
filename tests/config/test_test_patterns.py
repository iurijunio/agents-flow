import re

import pytest

from agents_flow.config.test_patterns import END, START, from_pattern, to_pattern


def test_make_test_round_trips():
    assert from_pattern(to_pattern("make test")) == "make test"


@pytest.mark.parametrize(
    "command", ["make test", "npm run test:unit", "cargo test --all", "./gradlew test", "go test ./..."]
)
def test_pattern_finds_its_command(command: str):
    assert re.search(to_pattern(command), f"cd x && {command} -v")
    assert re.search(to_pattern(command), command)
    assert from_pattern(to_pattern(command)) == command


@pytest.mark.parametrize(
    ("command", "text"),
    [("make test", "make tests"), ("make test", "remake test"), ("go test ./...", "go test ./.../x")],
)
def test_pattern_needs_the_whole_command(command: str, text: str):
    assert not re.search(to_pattern(command), text)


@pytest.mark.parametrize(
    ("pattern", "command"),
    [
        (START + "make test" + END, "make test"),
        (START + r"make\ test" + END, "make test"),
        (START + r"npm\ run\ test:unit" + END, "npm run test:unit"),
        (START + r"\./gradlew test" + END, "./gradlew test"),
        (START + "(npm|pnpm) test" + END, ""),
        (START + "py.*test" + END, ""),
        (r"\bmake test\b", ""),
        ("make test", ""),
        (START + END, ""),
    ],
)
def test_only_literal_patterns_give_a_command(pattern: str, command: str):
    assert from_pattern(pattern) == command

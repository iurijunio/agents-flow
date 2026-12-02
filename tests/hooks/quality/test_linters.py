"""Tests for the external linter gate source: parsing, running and the gate wiring."""

import json
import sys
from pathlib import Path

from agents_flow.config.model import Config
from agents_flow.hooks.quality.gate_entry import text_findings
from agents_flow.hooks.quality.linters import (
    command_args,
    json_messages,
    lint_findings,
    parsed_messages,
    run_linter,
    text_messages,
)

PYTHON = f'"{sys.executable}"'


def fake_linter(tmp_path: Path, payload: str) -> str:
    """Command template of a linter that reads stdin and writes `payload` to stdout."""
    script = tmp_path / "fake_linter.py"
    script.write_text(
        "import sys\nsys.stdin.read()\nsys.stdout.write(" + repr(payload) + ")\n",
        encoding="utf-8",
    )
    return f'{PYTHON} "{script}" {{path}}'


def eslint_output(*messages: dict[str, object]) -> str:
    return json.dumps([{"filePath": "a.tsx", "messages": list(messages)}])


def test_command_args_replaces_the_path_placeholder() -> None:
    assert command_args("tool --file {path} --quiet", Path("src/a.ts")) == [
        "tool",
        "--file",
        str(Path("src/a.ts")),
        "--quiet",
    ]


def test_json_messages_keeps_errors_only() -> None:
    output = eslint_output(
        {"line": 7, "ruleId": "no-console", "severity": 2},
        {"line": 9, "ruleId": "no-alert", "severity": 1},
        {"line": 0, "severity": 2},
    )
    assert json_messages(output) == [(7, "no-console"), (1, "lint")]


def test_json_messages_rejects_plain_text() -> None:
    assert json_messages("src/a.ts:4:2 error no-console") is None


def test_text_messages_reads_file_line_column() -> None:
    output = "src/a.ts:4:2: error no-console\n\n1 problem\n"
    assert text_messages(output) == [(4, "lint")]


def test_parsed_messages_prefers_json() -> None:
    assert parsed_messages("[]") == []


def test_run_linter_returns_stdout(tmp_path: Path) -> None:
    template = fake_linter(tmp_path, eslint_output())
    output = run_linter(template, Path("a.tsx"), "const a = 1\n", tmp_path)
    assert json.loads(output) == [{"filePath": "a.tsx", "messages": []}]


def test_run_linter_missing_command_gives_none(tmp_path: Path) -> None:
    missing = "definitely-not-a-linter-xyz {path}"
    assert run_linter(missing, Path("a.tsx"), "x", tmp_path) is None


def test_lint_findings_sorts_dedupes_and_prefixes_the_rule(tmp_path: Path) -> None:
    payload = eslint_output(
        {"line": 9, "ruleId": "b", "severity": 2},
        {"line": 2, "ruleId": "a", "severity": 2},
    )
    findings = lint_findings("a.tsx", "text", fake_linter(tmp_path, payload), tmp_path)
    assert [(finding.line, finding.rule) for finding in findings] == [(2, "lint:a"), (9, "lint:b")]
    assert findings[0].measure == 1
    assert findings[0].limit == 0


def test_text_findings_runs_the_configured_linter(tmp_path: Path) -> None:
    payload = eslint_output({"line": 3, "ruleId": "no-console", "severity": 2})
    config = Config(lint_stdin_commands={"tsx": fake_linter(tmp_path, payload)})
    findings = text_findings(tmp_path, config, "src/a.tsx", "const a = 1\n")
    assert [finding.rule for finding in findings] == ["lint:no-console"]


def test_text_findings_without_a_command_skips_the_linter(tmp_path: Path) -> None:
    config = Config()
    assert text_findings(tmp_path, config, "src/a.tsx", "const a = 1\n") == []


def test_text_findings_fails_open_on_a_broken_linter(tmp_path: Path) -> None:
    config = Config(lint_stdin_commands={"tsx": "definitely-not-a-linter-xyz {path}"})
    assert text_findings(tmp_path, config, "src/a.tsx", "const a = 1\n") == []


def test_parse_error_gets_its_own_rule() -> None:
    output = eslint_output(
        {"line": 1, "ruleId": None, "severity": 2, "fatal": True, "message": "Parsing error: ';' expected."}
    )
    assert json_messages(output) == [(1, "parse-error")]


def test_fatal_message_without_rule_id_is_a_parse_error() -> None:
    output = eslint_output(
        {"line": 2, "ruleId": None, "severity": 2, "message": "Parsing error: Unexpected token"}
    )
    assert json_messages(output) == [(2, "parse-error")]


def test_error_without_rule_id_keeps_the_generic_name() -> None:
    output = eslint_output({"line": 3, "ruleId": None, "severity": 2, "message": "Something went wrong"})
    assert json_messages(output) == [(3, "lint")]

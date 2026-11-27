import argparse

import pytest

from agents_flow.skill_scripts.common import script_io
from agents_flow.skill_scripts.common.script_io import EXIT_USAGE, LINE_CAP


def test_capped_keeps_sixty_lines() -> None:
    lines = [str(n) for n in range(100)]
    kept = script_io.capped(lines)
    assert len(kept) == LINE_CAP
    assert kept[-1] == "... 41 more lines"
    assert script_io.capped(lines[:LINE_CAP]) == lines[:LINE_CAP]


def test_report_ok_and_faults(capsys: pytest.CaptureFixture[str]) -> None:
    assert script_io.report([]) == 0
    assert script_io.report(["a", "b"]) == 1
    assert capsys.readouterr().out == "OK\na\nb\n"


def test_parse_args_returns_exit_codes() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    assert script_io.parse_args(parser, ["--help"]) == 0
    assert script_io.parse_args(parser, []) == EXIT_USAGE
    assert script_io.parse_args(parser, ["x"]).name == "x"


def test_usage_error_goes_to_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    assert script_io.usage_error(script_io.UsageError("bad")) == EXIT_USAGE
    assert capsys.readouterr().err == "error: bad\n"

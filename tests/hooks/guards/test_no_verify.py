"""`git commit` arguments that skip the git hooks."""

import pytest

from agents_flow.hooks.guards.no_verify import short_group, skips_hooks


@pytest.mark.parametrize(
    "arguments",
    [
        ["--no-verify"],
        ["-m", "fix", "-n"],
        ["-nm", "fix"],
        ["-an"],
        ["--message", "-n", "-n"],
        ["--no-verify=true"],
        ["--no-veri"],
    ],
)
def test_flags_that_skip_hooks(arguments):
    assert skips_hooks(arguments)


@pytest.mark.parametrize(
    "arguments",
    [
        ["-m", "-n"],
        ["-mn"],
        ["--message", "-n"],
        ["-m", "fix", "--", "-n"],
        ["--amend", "--no-edit"],
        ["--no-ver"],
        ["-Sn"],
        [],
    ],
)
def test_values_and_other_flags_do_not_count(arguments):
    assert not skips_hooks(arguments)


def test_short_group_reports_a_value_at_its_end():
    assert short_group("-am") == (False, True)
    assert short_group("-an") == (True, False)

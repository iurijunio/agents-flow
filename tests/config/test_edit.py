"""Format-keeping additions to the project config."""

import pytest

from agents_flow.config.edit import ConfigAdditions, edited_config
from agents_flow.config.model import ConfigError


def test_no_additions_keep_the_text() -> None:
    assert edited_config("x = 1\n", ConfigAdditions()) == "x = 1\n"


def test_absent_file_gets_version_and_key() -> None:
    text = edited_config(None, ConfigAdditions({"contract_paths": ("api/**",)}))
    assert text == 'format_version = 1\ncontract_paths = ["api/**"]\n'


def test_list_replaced_in_place_and_other_lines_kept() -> None:
    before = '# mine\ncontract_paths = [\n  "a/**",\n]\nfilter_line_cap = 70\n'
    text = edited_config(before, ConfigAdditions({"contract_paths": ("a/**", "b/**")}))
    assert text == '# mine\ncontract_paths = ["a/**", "b/**"]\nfilter_line_cap = 70\n'


def test_top_level_key_goes_before_first_table() -> None:
    before = 'filter_line_cap = 70\n\n[lint]\npy = "ruff check {path}"\n'
    text = edited_config(before, ConfigAdditions({"contract_paths": ("db/**",)}))
    assert text is not None
    assert text.index("contract_paths") < text.index("[lint]")


def test_table_keys_added_and_crlf_kept() -> None:
    before = '[lint]\r\npy = "ruff check {path}"\r\n\r\n[format]\r\npy = "ruff format {path}"\r\n'
    text = edited_config(before, ConfigAdditions(tables={"lint": {"ts": "npx eslint {path}"}}))
    expected = (
        '[lint]\r\npy = "ruff check {path}"\r\nts = "npx eslint {path}"\r\n'
        '\r\n[format]\r\npy = "ruff format {path}"\r\n'
    )
    assert text == expected


def test_new_table_appended() -> None:
    additions = ConfigAdditions(tables={"tiers.claude": {"default": "opus"}})
    text = edited_config("filter_line_cap = 70\n", additions)
    assert text == 'filter_line_cap = 70\n\n[tiers.claude]\ndefault = "opus"\n'


def test_bom_kept() -> None:
    text = edited_config("﻿filter_line_cap = 70\n", ConfigAdditions({"contract_paths": ("x/**",)}))
    assert text is not None
    assert text.startswith("﻿filter_line_cap")


def test_invalid_result_raises() -> None:
    with pytest.raises(ConfigError):
        edited_config('filter_line_cap = "many"\n', ConfigAdditions({"contract_paths": ("x",)}))


def test_existing_table_key_replaced() -> None:
    before = '[tiers.claude]\nfast = "haiku"\n'
    additions = ConfigAdditions(tables={"tiers.claude": {"fast": "sonnet"}})
    assert edited_config(before, additions) == '[tiers.claude]\nfast = "sonnet"\n'


def test_boolean_table_value_is_written_bare() -> None:
    text = edited_config("format_version = 1\n", ConfigAdditions(tables={"quality": {"english": True}}))
    assert text == "format_version = 1\n\n[quality]\nenglish = true\n"

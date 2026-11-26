import dataclasses

import pytest

from agents_flow.config.model import (
    DEFAULT_AGENTS_MD_LINE_CAP,
    DEFAULT_ENVELOPE_CHAR_CAP,
    DEFAULT_FILTER_LINE_CAP,
    DEFAULT_RESPONSE_CHAR_CAP,
    DEFAULT_SEARCH_LINE_CAP,
    DEFAULT_SESSION_TOKEN_LIMIT,
    DEFAULT_TIERS,
    Config,
    default_tiers,
)


def test_defaults():
    config = Config()
    assert config.session_token_limit == DEFAULT_SESSION_TOKEN_LIMIT
    assert config.agents_md_line_cap == DEFAULT_AGENTS_MD_LINE_CAP
    assert config.tiers == DEFAULT_TIERS
    assert (config.envelope_char_cap, config.response_char_cap) == (
        DEFAULT_ENVELOPE_CHAR_CAP,
        DEFAULT_RESPONSE_CHAR_CAP,
    )
    assert (config.filter_line_cap, config.search_line_cap) == (
        DEFAULT_FILTER_LINE_CAP,
        DEFAULT_SEARCH_LINE_CAP,
    )
    assert (config.format_commands, config.lint_commands, config.contract_paths) == ({}, {}, ())


def test_config_is_frozen_and_default_tiers_are_copies():
    with pytest.raises(dataclasses.FrozenInstanceError):
        Config().session_token_limit = 1
    tiers = default_tiers()
    tiers["claude"]["fast"] = "other"
    assert DEFAULT_TIERS["claude"]["fast"] == "haiku"

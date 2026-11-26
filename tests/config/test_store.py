import tomllib

import pytest

from agents_flow.config.model import Config, ConfigError
from agents_flow.config.paths import config_path
from agents_flow.config.store import config_text, parse_config, read_config, write_config


def test_missing_file_gives_defaults(tmp_path):
    assert read_config(tmp_path) == Config()


def test_missing_keys_keep_defaults_and_tiers_merge():
    limit = 1000
    config = parse_config({"session_token_limit": limit, "tiers": {"claude": {"fast": "x"}}})
    assert config.session_token_limit == limit
    assert config.tiers["claude"] == {"fast": "x", "default": "sonnet", "strong": "opus"}
    assert config.test_patterns == Config().test_patterns


def test_round_trip(tmp_path):
    config = Config(
        tiers={
            "claude": {"fast": "a", "default": "b", "strong": "c"},
            "codex": {"strong": "gpt"},
            "opencode": {"default": "p/m#high"},
        },
        session_token_limit=1234,
        test_patterns=(r"\bpytest\b",),
        format_commands={"py": 'ruff format "{path}"'},
        lint_commands={"py": "ruff check {path}"},
        contract_paths=("api/schema.json",),
        agents_md_line_cap=60,
        envelope_char_cap=900,
        response_char_cap=800,
        filter_line_cap=30,
        search_line_cap=20,
    )
    path = write_config(tmp_path, config)
    assert path == config_path(tmp_path)
    assert b"\r\n" not in path.read_bytes()
    assert read_config(tmp_path) == config


def test_text_is_valid_toml_with_format_version():
    assert tomllib.loads(config_text(Config()))["format_version"] == 1


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"format_version": 2}, "format_version"),
        ({"colour": 1}, "unknown config keys: colour"),
        ({"session_token_limit": 0}, "positive integer"),
        ({"session_token_limit": True}, "positive integer"),
        ({"filter_line_cap": -1}, "filter_line_cap must be a positive integer"),
        ({"test_patterns": "pytest"}, "list of strings"),
        ({"test_patterns": ["("]}, "not a valid regex"),
        ({"format": {"py": 1}}, r"\[format\]"),
        ({"tiers": {"vim": {}}}, "unknown tool"),
        ({"tiers": {"claude": {"huge": "x"}}}, "unknown tiers huge"),
        ({"tiers": []}, "one table per tool"),
    ],
)
def test_invalid_config_raises(data, message):
    with pytest.raises(ConfigError, match=message):
        parse_config(data)


def test_unreadable_toml_raises(tmp_path):
    config_path(tmp_path).parent.mkdir()
    config_path(tmp_path).write_text("= broken", encoding="utf-8")
    with pytest.raises(ConfigError, match=r"config\.toml"):
        read_config(tmp_path)

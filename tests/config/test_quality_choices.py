import pytest

from agents_flow.config.model import ConfigError, QualityConfig
from agents_flow.config.quality_choices import parse_quality, quality_lines
from agents_flow.config.store import parse_config_text


def test_values_are_read_and_missing_keys_keep_defaults():
    quality = parse_quality({"file_lines": 300, "english": True, "off": ["params"]})
    assert quality == QualityConfig(file_lines=300, english=True, off=("params",))


@pytest.mark.parametrize(
    ("table", "key"),
    [
        ({"size": 1}, "quality.size"),
        ({"enabled": "yes"}, "quality.enabled"),
        ({"params": 0}, "quality.params"),
        ({"function_lines": True}, "quality.function_lines"),
        ({"off": ["syntax"]}, "quality.off"),
        ({"off": ["nope"]}, "quality.off"),
        ({"off": "params"}, "quality.off"),
    ],
)
def test_bad_values_name_their_key(table, key):
    with pytest.raises(ConfigError) as caught:
        parse_quality(table)
    assert caught.value.key == key


BAD_KEY_LINE = 5


def test_bad_key_error_names_its_line():
    text = "format_version = 1\n\n[quality]\nfile_lines = 300\nsize = 2\n"
    with pytest.raises(ConfigError) as caught:
        parse_config_text(text)
    assert caught.value.line == BAD_KEY_LINE


def test_lines_read_back_unchanged():
    quality = QualityConfig(enabled=False, params=7, off=("english", "params"))
    text = "\n".join(quality_lines(quality)) + "\n"
    assert parse_config_text(text).quality == quality

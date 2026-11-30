import tomllib

import pytest

from agents_flow.config.model import ConfigError, PermissionChoices
from agents_flow.config.permission_choices import choices_lines, parse_choices


def test_parse_reads_every_key():
    choices = parse_choices({"off": ["delete"], "secrets_add": ["k/**"], "secrets_except": [".env.t"]})
    assert choices == PermissionChoices(("delete",), ("k/**",), (".env.t",))


def test_missing_keys_are_empty():
    assert parse_choices({}) == PermissionChoices()


@pytest.mark.parametrize(
    ("value", "message", "key"),
    [
        ([], "must be a table", "permissions"),
        ({"of": []}, "unknown keys of", "permissions.of"),
        ({"off": "delete"}, "off must be a list", "permissions.off"),
        ({"secrets_add": [""]}, "secrets_add must be a list", "permissions.secrets_add"),
        ({"off": ["Delete"]}, "'Delete' is not a rule id", "permissions.off"),
    ],
)
def test_bad_values_name_their_key(value, message, key):
    with pytest.raises(ConfigError, match=message) as caught:
        parse_choices(value)
    assert caught.value.key == key


def test_lines_read_back():
    choices = PermissionChoices(("delete",), ('a "b"',), ())
    data = tomllib.loads("\n".join(choices_lines(choices)))
    assert parse_choices(data["permissions"]) == choices

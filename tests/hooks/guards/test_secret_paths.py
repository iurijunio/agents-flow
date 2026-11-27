import pytest

from agents_flow.hooks.guards.secret_paths import is_secret, load_secrets, shell_file_operands
from agents_flow.permissions.tables import Secrets

SECRETS = Secrets(paths=(".env", ".env.*", "**/*.pem"), exceptions=(".env.example",))


@pytest.mark.parametrize("rel", [".env", ".env.local", "certs/a.pem", "certs\a.pem"])
def test_secret_paths(rel):
    assert is_secret(rel, SECRETS)


@pytest.mark.parametrize("rel", [".env.example", "src/.env", "a.pem.txt"])
def test_other_paths(rel):
    assert not is_secret(rel, SECRETS)


def test_operands_of_reading_programs_only():
    command = "CAT.EXE .env | grep -i key config.ini && echo .env && Get-Content -Path a.txt"
    assert shell_file_operands(command) == [".env", "key", "config.ini", "a.txt"]


def test_vendored_secrets_are_loaded(tmp_path, vendored_rules):
    assert ".env" in load_secrets(tmp_path).paths


def test_missing_rules_give_no_secrets(tmp_path, caplog):
    assert load_secrets(tmp_path) == Secrets()
    assert "no secret paths" in caplog.text

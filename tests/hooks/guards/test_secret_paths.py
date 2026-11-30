import pytest

from agents_flow.config.model import PermissionChoices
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
    assert ".env" in load_secrets(tmp_path, PermissionChoices()).paths


def test_project_secrets_are_joined(tmp_path, vendored_rules):
    choices = PermissionChoices(secrets_add=("keys/**",), secrets_except=(".env.test",))
    secrets = load_secrets(tmp_path, choices)
    assert is_secret("keys/a.txt", secrets)
    assert not is_secret(".env.test", secrets)
    assert is_secret(".env.local", secrets)


def test_missing_rules_give_only_project_secrets(tmp_path, caplog):
    assert load_secrets(tmp_path, PermissionChoices()) == Secrets()
    assert load_secrets(tmp_path, PermissionChoices(secrets_add=("k",))).paths == ("k",)
    assert "only project secret paths" in caplog.text

from agents_flow.config.model import PermissionChoices
from agents_flow.permissions.choices import apply_choices, joined
from agents_flow.permissions.rules import read_permissions
from tests.hooks.conftest import RULES_FIXTURE

KIT = read_permissions(RULES_FIXTURE)


def test_no_choices_keep_the_set():
    assert apply_choices(KIT, PermissionChoices()) == KIT


def test_off_rules_are_dropped_in_order():
    chosen = apply_choices(KIT, PermissionChoices(off=("delete", "schema")))
    assert [rule.id for rule in chosen.rules] == [
        "push",
        "branch",
        "dependency",
        "migration",
        "no-verify",
        "force-push",
    ]


def test_unknown_off_id_drops_nothing():
    assert apply_choices(KIT, PermissionChoices(off=("nothing",))).rules == KIT.rules


def test_secret_globs_join_without_repeats():
    choices = PermissionChoices(secrets_add=(".env", "keys/**"), secrets_except=(".env.test",))
    secrets = apply_choices(KIT, choices).secrets
    assert secrets.paths == (*KIT.secrets.paths, "keys/**")
    assert secrets.exceptions == (".env.example", ".env.test")


def test_joined_keeps_first_order():
    assert joined(("a", "b"), ("b", "c")) == ("a", "b", "c")

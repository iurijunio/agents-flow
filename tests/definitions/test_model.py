from agents_flow.definitions.model import Access, DefinitionError, Tier


def test_definition_error_keeps_issues_and_joins_message():
    error = DefinitionError(["a: one", "b: two"])
    assert error.issues == ("a: one", "b: two")
    assert str(error) == "a: one\nb: two"


def test_enums_use_contract_values():
    assert [tier.value for tier in Tier] == ["fast", "default", "strong"]
    assert [access.value for access in Access] == ["read-only", "shell", "edit"]

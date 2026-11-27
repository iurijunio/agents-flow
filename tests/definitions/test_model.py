from agents_flow.definitions.model import Access, Tier


def test_enums_use_contract_values():
    assert [tier.value for tier in Tier] == ["fast", "default", "strong"]
    assert [access.value for access in Access] == ["read-only", "shell", "edit"]

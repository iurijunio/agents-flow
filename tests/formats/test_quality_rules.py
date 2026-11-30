from agents_flow.formats.quality_rules import MEASURED_RULES, RULE_IDS, SYNTAX


def test_rule_ids_are_unique_and_syntax_cannot_be_turned_off():
    assert len(set(RULE_IDS)) == len(RULE_IDS)
    assert SYNTAX not in RULE_IDS


def test_measured_rules_are_rule_ids():
    assert set(RULE_IDS) >= MEASURED_RULES

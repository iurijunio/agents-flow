from agents_flow.formats.definition_error import DefinitionError


def test_definition_error_keeps_issues_and_joins_message():
    error = DefinitionError(["a: one", "b: two"])
    assert error.issues == ("a: one", "b: two")
    assert str(error) == "a: one\nb: two"

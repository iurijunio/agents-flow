from agents_flow.skill_scripts.common.errors import UsageError


def test_usage_error_is_an_exception() -> None:
    assert issubclass(UsageError, Exception)

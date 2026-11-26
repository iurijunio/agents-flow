import pytest

from agents_flow.hooks.adapters.contract import (
    PayloadError,
    require_text,
    response_text,
    text,
    token_count,
)


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        ("error text", "error text"),
        ({"stdout": "out", "stderr": "err", "interrupted": False}, "out\nerr"),
        ({"stdout": "", "output": "merged"}, "merged"),
        ({"filePath": "/a", "type": "create"}, ""),
        (None, ""),
    ],
)
def test_response_text(response, expected):
    assert response_text(response) == expected


def test_text_ignores_wrong_types_and_require_text_rejects_them():
    assert text({"a": 1}, "a") == ""
    with pytest.raises(PayloadError, match="'a'"):
        require_text({"a": ""}, "a")


@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        (50, 50),
        ({"total_tokens": 70, "input_tokens": 1}, 70),
        ({"input_tokens": 30, "output_tokens": 5}, 35),
        ({"cached": 9}, 0),
        (True, 0),
        (None, 0),
    ],
)
def test_token_count(usage, expected):
    assert token_count(usage) == expected

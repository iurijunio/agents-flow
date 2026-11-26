import pytest

from agents_flow.definitions.frontmatter import parse_document, split_document


def test_split_returns_frontmatter_and_body():
    frontmatter, body = split_document('+++\nname = "a"\n+++\nBody\n')
    assert frontmatter == 'name = "a"'
    assert body == "Body\n"


def test_split_accepts_crlf_line_endings():
    frontmatter, body = split_document('+++\r\nname = "a"\r\n+++\r\nBody\r\n')
    assert frontmatter == 'name = "a"'
    assert body == "Body\n"


def test_split_rejects_missing_opening_fence():
    with pytest.raises(ValueError, match="must start"):
        split_document('name = "a"\n+++\n')


def test_split_rejects_missing_closing_fence():
    with pytest.raises(ValueError, match="closing"):
        split_document('+++\nname = "a"\n')


def test_parse_reads_toml_fields():
    raw = parse_document('+++\nname = "a"\npartials = ["x"]\n+++\nBody\n')
    assert raw.fields == {"name": "a", "partials": ["x"]}
    assert raw.body == "Body\n"


def test_parse_rejects_invalid_toml():
    with pytest.raises(ValueError, match="invalid TOML"):
        parse_document("+++\nname = \n+++\n")

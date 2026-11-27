from agents_flow.hooks.context.constitution_format import Article, is_removed, parse_articles

TEXT = """# Constitution
- **C1** Python 3.13 only — check: pyproject.toml
- **C2** Queries go through the repository — check: reviewer — paths: src/db/**, {lib,app}/db/**
- C3 Plain id — check: test
Not an article
- **C40**x no space
"""


def test_articles_in_order_with_paths():
    assert parse_articles(TEXT) == [
        Article("C1", "- **C1** Python 3.13 only — check: pyproject.toml", (), 2),
        Article(
            "C2",
            "- **C2** Queries go through the repository — check: reviewer",
            ("src/db/**", "{lib,app}/db/**"),
            3,
        ),
        Article("C3", "- C3 Plain id — check: test", (), 4),
    ]


def test_empty_text_has_no_articles():
    assert parse_articles("") == []


def test_removed_articles():
    removed, live = parse_articles("- C4 Old rule — removed\n- C5 Keep removedness out — check: x\n")
    assert is_removed(removed)
    assert not is_removed(live)

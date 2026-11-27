from agents_flow.config.paths import path_rules_folder
from agents_flow.hooks.context.rule_sources import Snippet, article_snippets, rule_snippets
from tests.hooks.context.rule_files import write_constitution, write_migrations_rule


def test_rule_snippet_has_a_title_and_the_body(tmp_path):
    write_migrations_rule(tmp_path)
    assert rule_snippets(tmp_path) == [
        Snippet(
            "rule:migrations",
            ("**/migrations/**",),
            (
                "Path rule `migrations`:",
                "Add a new numbered migration.",
                "Never edit an applied migration.",
            ),
        )
    ]


def test_no_rules_folder_gives_no_rules(tmp_path):
    assert rule_snippets(tmp_path) == []


def test_bad_rule_files_are_skipped_and_logged(tmp_path, caplog):
    write_migrations_rule(tmp_path)
    (path_rules_folder(tmp_path) / "broken.md").write_text("no fence\n", encoding="utf-8")
    (path_rules_folder(tmp_path) / "nopaths.md").write_text('+++\nname = "x"\n+++\nbody\n', encoding="utf-8")
    assert [snippet.key for snippet in rule_snippets(tmp_path)] == ["rule:migrations"]
    assert caplog.text.count("skipped") == len(["broken.md", "nopaths.md"])


def test_only_live_articles_with_paths_are_snippets(tmp_path):
    write_constitution(tmp_path)
    assert article_snippets(tmp_path) == [
        Snippet(
            "article:C2",
            ("src/db/**",),
            ("Constitution **C2** Queries go through the repository layer — check: reviewer",),
        )
    ]


def test_no_constitution_gives_no_articles(tmp_path):
    assert article_snippets(tmp_path) == []


def test_covers_any_path(tmp_path):
    snippet = Snippet("rule:x", ("src/db/**",), ("x",))
    assert snippet.covers(["README.md", "src/db/a.py"])
    assert not snippet.covers(["README.md"])

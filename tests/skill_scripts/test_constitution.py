from pathlib import Path

import pytest

from agents_flow.skill_scripts import constitution
from agents_flow.skill_scripts.common.script_io import EXIT_USAGE
from tests.skill_scripts.sample_docs import CONSTITUTION, write_doc

DOC = "docs/constitution.md"


def run(root: Path, *argv: str) -> int:
    return constitution.main(list(argv), root)


def articles(count: int) -> str:
    return "# Constitution\n" + "".join(f"- C{n} Rule {n} — check: test {n}\n" for n in range(1, count + 1))


def test_valid_constitution_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_doc(tmp_path, DOC, CONSTITUTION)
    assert run(tmp_path, "check") == 0
    assert capsys.readouterr().out == "OK\n"


def test_sixteen_articles_fail(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_doc(tmp_path, DOC, articles(16))
    assert run(tmp_path, "check") == 1
    assert "16 articles; keep at most 15" in capsys.readouterr().out


def test_removed_articles_do_not_count(tmp_path: Path) -> None:
    write_doc(tmp_path, DOC, articles(15) + "- C16 Old rule — removed\n")
    assert run(tmp_path, "check") == 0


def test_each_fault_is_listed(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = CONSTITUTION.replace(" — check: import scan", "").replace("src/db/**", "src/[ab]/*")
    write_doc(tmp_path, DOC, text + "- C3 Again — check: x\n")
    assert run(tmp_path, "check") == 1
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "docs/constitution.md: C3 is used twice (give it a new id).",
        "docs/constitution.md:2: C1 has no check (use `- C<n> <rule> — check: <how to check it>`).",
        "docs/constitution.md:3: C2 glob 'src/[ab]/*' is not supported (use `**`, `*` and `{a,b}` only).",
    ]


def test_missing_constitution_is_a_fault(tmp_path: Path) -> None:
    assert run(tmp_path, "check") == 1


def test_relevant_picks_matching_and_unscoped(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_doc(tmp_path, DOC, CONSTITUTION)
    assert run(tmp_path, "relevant", "src/db/user.py") == 0
    ids = [line.split()[1] for line in capsys.readouterr().out.splitlines()]
    assert ids == ["**C1**", "**C2**", "**C3**"]


def test_relevant_skips_other_scoped_articles(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_doc(tmp_path, DOC, CONSTITUTION)
    assert run(tmp_path, "relevant", "src/ui/view.py") == 0
    assert "C2" not in capsys.readouterr().out


def test_usage(tmp_path: Path) -> None:
    assert run(tmp_path, "relevant") == EXIT_USAGE
    assert run(tmp_path, "--help") == 0

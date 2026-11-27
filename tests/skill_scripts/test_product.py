from pathlib import Path

import pytest

from agents_flow.skill_scripts import product
from agents_flow.skill_scripts.common.script_io import EXIT_USAGE
from tests.skill_scripts.sample_docs import PRODUCT, write_doc, write_work


def run(root: Path, *argv: str) -> int:
    return product.main(list(argv), root)


def test_set_feature_active_with_work(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_doc(tmp_path, "docs/product.md", PRODUCT)
    write_work(tmp_path)
    assert run(tmp_path, "set", "F2", "active", "--work", "docs/work/9-sample.md") == 0
    assert "- F2 Reports — status: active — work: 9-sample.md" in path.read_text(encoding="utf-8")
    assert run(tmp_path, "check") == 0
    assert capsys.readouterr().out.splitlines() == ["OK", "OK"]


def test_set_active_without_work_is_a_fault(tmp_path: Path) -> None:
    path = write_doc(tmp_path, "docs/product.md", PRODUCT)
    assert run(tmp_path, "set", "F2", "active") == 1
    assert path.read_text(encoding="utf-8") == PRODUCT


def test_set_unknown_feature_is_usage_error(tmp_path: Path) -> None:
    write_doc(tmp_path, "docs/product.md", PRODUCT)
    assert run(tmp_path, "set", "F9", "done") == EXIT_USAGE


def test_features_lists_each_feature(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_doc(tmp_path, "docs/product.md", PRODUCT)
    assert run(tmp_path, "features") == 0
    assert capsys.readouterr().out.splitlines() == [
        "F1 done — Login — work: none",
        "F2 todo — Reports — work: none",
    ]


def test_check_lists_faults(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = PRODUCT.replace("## Users\n- Developers: speed\n", "").replace("status: todo", "status: later")
    write_doc(tmp_path, "docs/product.md", text)
    assert run(tmp_path, "check") == 1
    out = capsys.readouterr().out
    assert "Missing section `## Users`" in out
    assert "F2 status 'later'" in out


def test_missing_product_and_bad_usage(tmp_path: Path) -> None:
    assert run(tmp_path, "features") == EXIT_USAGE
    assert run(tmp_path, "set", "G2", "done") == EXIT_USAGE
    assert run(tmp_path, "--help") == 0

"""Installer command line."""

from pathlib import Path

import pytest

from agents_flow.install.commands.cli import main
from agents_flow.install.dev_install import package_folder


def test_refuses_this_repository(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["status", "--target", str(package_folder().parent)]) == 1
    assert "Refused" in capsys.readouterr().err


def test_stop_is_reported(tmp_path: Path, kit: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["uninstall", "--target", str(tmp_path), "--kit", str(kit), "--yes"]) == 1
    assert "Stopped: the kit is not installed here" in capsys.readouterr().err


def test_status_runs(tmp_path: Path, kit: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["status", "--target", str(tmp_path), "--kit", str(kit)]) == 1
    assert capsys.readouterr().out.startswith("not installed")

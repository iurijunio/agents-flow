"""Install test fixtures: a copy of the fixture kit and a scratch project after a dev install."""

import shutil
import sys
from pathlib import Path

import pytest

from agents_flow.cli import main
from tests.conftest import FIXTURE_KIT
from tests.hooks.conftest import RULES_FIXTURE


@pytest.fixture
def kit(tmp_path: Path) -> Path:
    """The fixture kit plus the fixture permission rules."""
    folder = tmp_path / "kit"
    shutil.copytree(FIXTURE_KIT, folder)
    (folder / "permissions").mkdir()
    shutil.copyfile(RULES_FIXTURE, folder / "permissions" / "rules.toml")
    return folder


@pytest.fixture
def target(tmp_path: Path, kit: Path) -> Path:
    """A scratch project after a dev install for every tool."""
    folder = tmp_path / "project"
    folder.mkdir()
    assert (
        main(["--kit", str(kit), "--target", str(folder), "--dev-install", "--python", sys.executable]) == 0
    )
    return folder

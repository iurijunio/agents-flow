"""Plan test fixtures: an install record and machine paths."""

from pathlib import Path

import pytest

from agents_flow.install.manifest import Install, KitVersion, Machine


@pytest.fixture
def install() -> Install:
    return Install(KitVersion("0.1.0", "abc123"), ("claude",), "python3")


@pytest.fixture
def machine(tmp_path: Path) -> Machine:
    return Machine("/usr/bin/python3", str(tmp_path))

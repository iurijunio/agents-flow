"""Quality gate fixtures."""

from pathlib import Path

import pytest

from tests.hooks.quality.project_repo import Project, init_project


@pytest.fixture
def project(tmp_path: Path) -> Project:
    """An initialized git repository without commits."""
    return init_project(tmp_path)

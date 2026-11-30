from pathlib import Path

from agents_flow.config.paths import MACHINE_FILE
from agents_flow.install.manifest import Machine, machine_text
from agents_flow.install.plan.actions import CHANGE, CREATE, SKIP
from agents_flow.install.plan.machine import machine_action, machine_drift
from tests.install.plan.files import put

HERE = Machine("/usr/bin/python3", "/work/p")


def test_machine_drift_names_the_paths_that_differ():
    assert machine_drift(HERE, HERE) == ()
    assert machine_drift(Machine("C:/Python/python.exe", "/work/p"), HERE) == ("python_path",)
    assert machine_drift(None, HERE) == ("python_path", "project_root")


def test_machine_action_creates_changes_or_skips(tmp_path: Path):
    assert machine_action(tmp_path, HERE).kind == CREATE
    put(tmp_path, MACHINE_FILE.as_posix(), machine_text(Machine("/other/python", "/work/p")))
    assert machine_action(tmp_path, HERE).kind == CHANGE
    put(tmp_path, MACHINE_FILE.as_posix(), machine_text(HERE))
    assert machine_action(tmp_path, HERE).kind == SKIP

"""Machine paths in the plan: detect another machine and rewrite the machine file."""

from pathlib import Path

from agents_flow.config.paths import MACHINE_FILE
from agents_flow.install.manifest import Machine, machine_text
from agents_flow.install.plan.actions import Action, file_action
from agents_flow.install.writer import read_project_text


def machine_drift(recorded: Machine | None, current: Machine) -> tuple[str, ...]:
    """Names of the machine paths that differ from this run; all of them when none are recorded."""
    names = ("python_path", "project_root")
    if recorded is None:
        return names
    return tuple(name for name in names if getattr(recorded, name) != getattr(current, name))


def machine_action(root: Path, machine: Machine) -> Action:
    """Write the machine file with this run's paths."""
    path = MACHINE_FILE.as_posix()
    return file_action(path, read_project_text(root, path), machine_text(machine))

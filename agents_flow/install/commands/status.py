"""`status`: kit versions and drift. Exit 0 when clean, 1 on any drift.

Drift: a different clone, a kit file edited or missing, machine paths from another machine, a
manual snippet not yet added, a missing or stale pre-commit hook (or its missing line), a bad
project config key.
"""

from collections.abc import Callable

from agents_flow.config.model import ConfigError
from agents_flow.config.store import locate_error, read_config
from agents_flow.install.commands import texts
from agents_flow.install.commands.options import RunOptions
from agents_flow.install.dev_install import package_folder
from agents_flow.install.git_state import clone_version
from agents_flow.install.manifest import (
    KitVersion,
    Manifest,
    ManifestError,
    current_machine,
    read_machine,
    read_manifest,
    sha256_text,
)
from agents_flow.install.merge.json_merge import manual_missing
from agents_flow.install.merge.result import KIND_MANUAL
from agents_flow.install.plan.machine import machine_drift
from agents_flow.install.pre_commit import HOOK_FILE, MISSING, hook_drift, hook_place, manual_line
from agents_flow.install.writer import read_project_text
from agents_flow.permissions.project import check_off
from agents_flow.permissions.rules import KIT_RULES, read_permissions

EXIT_CLEAN = 0
EXIT_DRIFT = 1
SHORT_COMMIT = 12


def version_text(version: KitVersion) -> str:
    """`<version> (<commit>[, dirty])`."""
    dirty = texts.VERSION_DIRTY if version.dirty else ""
    return texts.VERSION.format(version=version.version, commit=version.commit[:SHORT_COMMIT], dirty=dirty)


def file_drift(options: RunOptions, manifest: Manifest) -> list[str]:
    """Kit files that are missing or differ from what the kit wrote."""
    lines = []
    for path, digest in sorted(manifest.files.items()):
        text = read_project_text(options.target, path)
        if text is None:
            lines.append(texts.STATUS_MISSING.format(path=path))
        elif sha256_text(text) != digest:
            lines.append(texts.STATUS_EDITED.format(path=path))
    return lines


def machine_lines(options: RunOptions, manifest: Manifest) -> list[str]:
    """Machine paths recorded by another machine; `update` rewrites them."""
    try:
        current = current_machine(options.target, manifest.install.python)
    except ManifestError as error:
        return [texts.STATUS_MACHINE.format(error=error)]
    drift = machine_drift(read_machine(options.target), current)
    return [texts.STATUS_OTHER_MACHINE.format(name=name) for name in drift]


def manual_lines(options: RunOptions, manifest: Manifest) -> list[str]:
    """Manual (JSONC) files that still lack kit entries."""
    lines = []
    for path, shared in sorted(manifest.shared.items()):
        if shared.kind == KIND_MANUAL:
            missing = manual_missing(read_project_text(options.target, path) or "", shared.entries)
            lines += [texts.STATUS_MANUAL.format(path=path, pointer=entry.pointer) for entry in missing]
    return lines


def pre_commit_lines(options: RunOptions, manifest: Manifest) -> list[str]:
    """The recorded pre-commit hook when it is missing, stale, or lacks its manual line."""
    recorded, python = manifest.install.pre_commit, manifest.install.python
    if not recorded:
        return []
    place = hook_place(options.target)
    try:
        python_path = current_machine(options.target, python).python_path
    except ManifestError:  # swallow: machine_lines reports the missing Python
        return []
    code = hook_drift(place, recorded, python_path) if place else MISSING
    shown = place.shown if place else HOOK_FILE
    return [texts.STATUS_PRE_COMMIT[code].format(path=shown, line=manual_line(python))] if code else []


def config_lines(options: RunOptions) -> list[str]:
    """A bad project config key, with its line."""
    try:
        check_off(read_permissions(options.kit / KIT_RULES), read_config(options.target))
    except ConfigError as error:
        return [texts.STATUS_CONFIG.format(error=locate_error(options.target, error))]
    return []


def run_status(options: RunOptions, out: Callable[[str], None]) -> int:
    """Print the status of the kit in the target and return the exit code."""
    manifest = read_manifest(options.target)
    clone = clone_version(package_folder().parent)
    if manifest is None:
        out(texts.STATUS_NOT_INSTALLED.format(clone=version_text(clone)))
        return EXIT_DRIFT
    installed = manifest.install.kit
    tools = ", ".join(manifest.install.tools)
    out(texts.STATUS_HEAD.format(installed=version_text(installed), clone=version_text(clone), tools=tools))
    drift = [] if installed == clone else [texts.STATUS_CLONE_DIFFERS]
    drift += file_drift(options, manifest) + machine_lines(options, manifest)
    drift += manual_lines(options, manifest) + pre_commit_lines(options, manifest) + config_lines(options)
    for line in drift or [texts.STATUS_CLEAN]:
        out(line)
    return EXIT_DRIFT if drift else EXIT_CLEAN

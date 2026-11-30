"""Read and write the install manifest and the machine file: one format, one module."""

import hashlib
import json
import shutil
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import TypeVar

from agents_flow.config.paths import machine_path, manifest_path, state_folder
from agents_flow.formats.manifest_view import FILES_KEY, PRE_COMMIT_KEY, QUALITY_BASELINE_KEY
from agents_flow.install.merge.prior import CHOICES
from agents_flow.install.merge.result import KIND_JSON, KIND_MANUAL, KIND_MARKERS, KIND_TOML, OwnedEntry

FORMAT_VERSION = 1
MACHINE_FORMAT_VERSION = 1
PENDING_FORMAT_VERSION = 1
SHARED_KINDS = (KIND_JSON, KIND_TOML, KIND_MARKERS, KIND_MANUAL)
PRE_COMMIT_KIT = "kit"
PRE_COMMIT_MANUAL = "manual"
PRE_COMMIT_MODES = (PRE_COMMIT_KIT, PRE_COMMIT_MANUAL)


T = TypeVar("T")


class ManifestError(ValueError):
    """A manifest or machine file with a missing key, a bad value or a newer format."""


@dataclass(frozen=True)
class KitVersion:
    """The kit that made the install: package version, clone commit and its dirty flag."""

    version: str
    commit: str
    dirty: bool = False


@dataclass(frozen=True)
class Install:
    """What one install was made with. `declined`: offers the user said no to, not asked again.

    `quality_baseline`: the commit of the first install ("" without commits, None when an older
    manifest lacks the key). `pre_commit`: `kit`, `manual`, or "" when the hook is not installed.
    """

    kit: KitVersion
    tools: tuple[str, ...]
    python: str
    declined: tuple[str, ...] = ()
    quality_baseline: str | None = None
    pre_commit: str = ""


@dataclass(frozen=True)
class SharedFile:
    """A user file the kit merged into: the entries it wrote and the user's conflict choices."""

    kind: str
    created: bool
    entries: tuple[OwnedEntry, ...] = ()
    choices: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Manifest:
    """Everything the kit owns in a project."""

    install: Install
    files: Mapping[str, str] = field(default_factory=dict)
    shared: Mapping[str, SharedFile] = field(default_factory=dict)


@dataclass(frozen=True)
class Machine:
    """Absolute paths of the machine that ran the last install or update."""

    python_path: str
    project_root: str


def sha256_text(text: str) -> str:
    """Hash of a whole file, as written in UTF-8."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def manifest_text(manifest: Manifest) -> str:
    """The manifest as JSON text with sorted keys."""
    install = manifest.install
    data: dict[str, object] = {
        "format_version": FORMAT_VERSION,
        "kit": {"version": install.kit.version, "commit": install.kit.commit, "dirty": install.kit.dirty},
        "tools": list(install.tools),
        "python": install.python,
        "declined": list(install.declined),
        QUALITY_BASELINE_KEY: install.quality_baseline or "",
        FILES_KEY: dict(manifest.files),
        "shared": {path: shared_data(item) for path, item in manifest.shared.items()},
    }
    if install.pre_commit:
        data[PRE_COMMIT_KEY] = install.pre_commit
    return json_text(data)


def shared_data(item: SharedFile) -> dict[str, object]:
    """JSON data of one shared file."""
    return {
        "kind": item.kind,
        "created": item.created,
        "entries": [entry_data(entry) for entry in item.entries],
        "choices": dict(item.choices),
    }


def entry_data(entry: OwnedEntry) -> dict[str, object]:
    """JSON data of one owned entry; `in_array` is written only when true."""
    data: dict[str, object] = {"pointer": entry.pointer, "value": entry.value}
    if entry.in_array:
        data["in_array"] = True
    return data


def parse_manifest(text: str) -> Manifest:
    """Parse manifest text. Raise ManifestError on a bad shape or a newer format."""
    data = load_object(text, "manifest")
    check_version(data, FORMAT_VERSION, "manifest")
    kit = require(data, "kit", dict, "manifest")
    install = Install(
        kit=KitVersion(
            require(kit, "version", str, "kit"),
            require(kit, "commit", str, "kit"),
            require(kit, "dirty", bool, "kit"),
        ),
        tools=tuple(string_list(require(data, "tools", list, "manifest"), "tools")),
        python=require(data, "python", str, "manifest"),
        declined=tuple(string_list(optional_list(data, "declined"), "declined")),
        quality_baseline=optional_text(data, QUALITY_BASELINE_KEY),
        pre_commit=pre_commit_mode(data),
    )
    files = string_map(require(data, FILES_KEY, dict, "manifest"), FILES_KEY)
    shared = {
        path: parse_shared(item, path) for path, item in require(data, "shared", dict, "manifest").items()
    }
    return Manifest(install, files, shared)


def parse_shared(item: object, path: str) -> SharedFile:
    """Parse one shared file entry."""
    if not isinstance(item, dict):
        raise ManifestError(f"shared {path}: not an object")
    kind = require(item, "kind", str, path)
    if kind not in SHARED_KINDS:
        raise ManifestError(f"shared {path}: unknown kind {kind!r}")
    choices = string_map(require(item, "choices", dict, path), path)
    bad = sorted(pointer for pointer, choice in choices.items() if choice not in CHOICES)
    if bad:
        raise ManifestError(f"shared {path}: bad choice for {', '.join(bad)}")
    entries = tuple(parse_entry(entry, path) for entry in require(item, "entries", list, path))
    return SharedFile(kind, require(item, "created", bool, path), entries, choices)


def parse_entry(entry: object, path: str) -> OwnedEntry:
    """Parse one owned entry of a shared file."""
    if not isinstance(entry, dict) or "value" not in entry:
        raise ManifestError(f"shared {path}: an entry needs a pointer and a value")
    in_array = entry.get("in_array", False)
    if not isinstance(in_array, bool):
        raise ManifestError(f"shared {path}: in_array must be a boolean")
    return OwnedEntry(require(entry, "pointer", str, path), entry["value"], in_array)


def read_manifest(root: Path) -> Manifest | None:
    """The project's manifest, or None when the kit is not installed."""
    path = manifest_path(root)
    return parse_manifest(path.read_text(encoding="utf-8")) if path.is_file() else None


def machine_text(machine: Machine) -> str:
    """The machine file as JSON text with sorted keys."""
    data = {
        "format_version": MACHINE_FORMAT_VERSION,
        "python_path": machine.python_path,
        "project_root": machine.project_root,
    }
    return json_text(data)


def parse_machine(text: str) -> Machine:
    """Parse machine file text. Raise ManifestError on a bad shape or a newer format."""
    data = load_object(text, "machine file")
    check_version(data, MACHINE_FORMAT_VERSION, "machine file")
    return Machine(
        require(data, "python_path", str, "machine file"),
        require(data, "project_root", str, "machine file"),
    )


def read_machine(root: Path) -> Machine | None:
    """The machine file of the project, or None when it is missing."""
    path = machine_path(root)
    return parse_machine(path.read_text(encoding="utf-8")) if path.is_file() else None


def current_machine(root: Path, python: str) -> Machine:
    """The machine paths of this run. `python` is a command on PATH or a path to the interpreter."""
    found = shutil.which(python)
    if found is None:
        raise ManifestError(f"python command not found: {python}")
    return Machine(str(Path(found).resolve()), str(root.resolve()))


def pending_path(root: Path) -> Path:
    """Shared files an unfinished run created, kept until the manifest is written (git-ignored)."""
    return state_folder(root) / "pending.json"


def read_pending(root: Path) -> frozenset[str]:
    """Paths of the shared files that an unfinished run created."""
    path = pending_path(root)
    if not path.is_file():
        return frozenset()
    data = load_object(path.read_text(encoding="utf-8"), "pending file")
    check_version(data, PENDING_FORMAT_VERSION, "pending file")
    return frozenset(string_list(require(data, "created", list, "pending file"), "pending file"))


def write_pending(root: Path, created: frozenset[str]) -> None:
    """Record the shared files a run is about to create, joined with any earlier record."""
    path = pending_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json_text(
            {"format_version": PENDING_FORMAT_VERSION, "created": sorted(created | read_pending(root))}
        ),
        encoding="utf-8",
    )


def clear_pending(root: Path) -> None:
    """Drop the record once the manifest holds the created flags."""
    pending_path(root).unlink(missing_ok=True)


def json_text(data: Mapping[str, object]) -> str:
    """JSON text, UTF-8 friendly, sorted keys, two-space indent, final newline."""
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def load_object(text: str, label: str) -> dict:
    """Parse JSON text that must hold an object."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise ManifestError(f"{label}: not valid JSON ({error})") from error
    if not isinstance(data, dict):
        raise ManifestError(f"{label}: not a JSON object")
    return data


def check_version(data: dict, supported: int, label: str) -> None:
    """Reject a missing format version or one newer than this kit reads."""
    version = data.get("format_version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ManifestError(f"{label}: bad format_version {version!r}")
    if version > supported:
        raise ManifestError(f"{label}: format {version} is newer than this kit ({supported}); update the kit")


def require(data: dict, key: str, kind: type[T], label: str) -> T:
    """Value of a key that must be present with the given type."""
    value = data.get(key)
    if not isinstance(value, kind):
        raise ManifestError(f"{label}: {key!r} must be a {kind.__name__}")
    return value


def optional_list(data: dict, key: str) -> list:
    """A list value that may be absent (an older manifest); absent means empty."""
    return require(data, key, list, "manifest") if key in data else []


def optional_text(data: dict, key: str) -> str | None:
    """A string value that may be absent (an older manifest); absent gives None."""
    return require(data, key, str, "manifest") if key in data else None


def pre_commit_mode(data: dict) -> str:
    """The recorded pre-commit mode, or "" when the hook is not installed."""
    mode = optional_text(data, PRE_COMMIT_KEY) or ""
    if mode and mode not in PRE_COMMIT_MODES:
        raise ManifestError(f"manifest: unknown {PRE_COMMIT_KEY} {mode!r}")
    return mode


def string_list(values: list, label: str) -> list[str]:
    """A list that must hold only strings."""
    if not all(isinstance(value, str) for value in values):
        raise ManifestError(f"{label}: every item must be a string")
    return values


def string_map(values: dict, label: str) -> dict[str, str]:
    """An object that must map strings to strings."""
    if not all(isinstance(value, str) for value in values.values()):
        raise ManifestError(f"{label}: every value must be a string")
    return values

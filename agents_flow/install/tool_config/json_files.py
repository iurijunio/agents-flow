"""Read and merge a tool's JSON config. Keys the kit does not own stay as they are.

Dev install only: the kit replaces its own hook entries and adds its rules; a full merge with a
manifest comes in the installer stage.
"""

import json
from pathlib import Path, PurePosixPath

from agents_flow.install.writer import resolve_inside
from agents_flow.render.rendered import RenderedFile


class ConfigFileError(ValueError):
    """An existing tool config cannot be merged."""


def read_object(target: Path, relative: PurePosixPath) -> dict:
    """The JSON object in the target file, or {} when the file is missing."""
    path = resolve_inside(target, relative)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ConfigFileError(f"{relative}: {error}") from error
    if not isinstance(data, dict):
        raise ConfigFileError(f"{relative}: must hold a JSON object")
    return data


def object_field(data: dict, key: str, relative: PurePosixPath) -> dict:
    """An object field of the config, {} when missing."""
    value = data.get(key, {})
    if not isinstance(value, dict):
        raise ConfigFileError(f"{relative}: '{key}' must be an object")
    return value


def list_field(data: dict, key: str, relative: PurePosixPath) -> list:
    """A list field of the config, [] when missing."""
    value = data.get(key, [])
    if not isinstance(value, list):
        raise ConfigFileError(f"{relative}: '{key}' must be a list")
    return value


def with_owned(data: dict, values: dict, where: str) -> dict:
    """The object with the kit's `values`; a different value the project set itself is an error."""
    for key, value in values.items():
        if key in data and data[key] != value:
            raise ConfigFileError(f"{where}.{key} is {data[key]!r}; agents-flow sets it to {value!r}")
    return {**data, **values}


def json_file(relative: PurePosixPath, data: dict) -> RenderedFile:
    """The config as indented JSON with a final new line."""
    return RenderedFile(relative, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def added(existing: list, new: list) -> list:
    """Existing items, then the new items not already there."""
    return [*existing, *(item for item in new if item not in existing)]


def is_kit_group(group: object, marker: str) -> bool:
    """True for a hook group whose command runs the kit's entry script."""
    if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
        return False
    return any(isinstance(hook, dict) and marker in str(hook.get("command", "")) for hook in group["hooks"])


def command_group(command: str, windows: str = "") -> dict:
    """One hook group that runs `command` for every match of the event.

    `windows` is a Windows-only override (`commandWindows`, Codex); empty means none.
    """
    hook = {"type": "command", "command": command}
    if windows:
        hook["commandWindows"] = windows
    return {"hooks": [hook]}


def merged_hooks(existing: dict, events: tuple[str, ...], group: dict, marker: str) -> dict:
    """The `hooks` object: other groups kept, the kit group replaced or added for each event."""
    result = dict(existing)
    for event in events:
        groups = existing.get(event, [])
        if not isinstance(groups, list):
            raise ConfigFileError(f"hooks.{event} must be a list")
        result[event] = [
            *(group for group in groups if not is_kit_group(group, marker)),
            group,
        ]
    return result

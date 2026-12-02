"""OpenCode project config cleanup: what only repeats the user's global config, and inline keys.

A `provider.<id>` block the global config also defines, and a project `model` equal to the global
one, are offered for removal. A provider only the project defines is never offered. A provider
with an inline `options.apiKey` (not an `{env:...}` reference) gets a warning: the key sits in a
file that git may track. The removed keys are the user's choice, not kit entries, so `uninstall`
does not bring them back.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from agents_flow.install.merge.jsonc import loads_jsonc
from agents_flow.install.merge.pointer import pointer_of
from agents_flow.install.merge.text_style import split_style

GLOBAL_FOLDER = "opencode"
GLOBAL_FILES = ("opencode.json", "opencode.jsonc")
ENV_REFERENCE = "{env:"
CLEANUP_ID = "opencode:cleanup"


@dataclass(frozen=True)
class Cleanup:
    """Pointers the user may remove from the project config, and providers with an inline key."""

    pointers: tuple[str, ...] = ()
    inline_keys: tuple[str, ...] = ()


@dataclass(frozen=True)
class CleanupOffer:
    """The cleanup question as a declinable offer; `ident` goes to the manifest's `declined`."""

    ident: str
    pointers: tuple[str, ...]

    def label(self) -> str:
        """Text of the report line."""
        return "remove settings that repeat the global OpenCode config: " + ", ".join(self.pointers)


def global_folder(environ: Mapping[str, str], home: Path) -> Path:
    """The OpenCode global config folder: `$XDG_CONFIG_HOME/opencode`, else `~/.config/opencode`."""
    base = environ.get("XDG_CONFIG_HOME") or str(home / ".config")
    return Path(base) / GLOBAL_FOLDER


def read_object(text: str | None) -> dict:
    """The JSON or JSONC object of a config text; empty when absent or unreadable."""
    if text is None:
        return {}
    try:
        data = loads_jsonc(split_style(text)[0])
    except ValueError:  # swallow: an unreadable config offers no cleanup
        return {}
    return data if isinstance(data, dict) else {}


def read_global(folder: Path) -> dict:
    """The global config object; empty when there is none or it cannot be read."""
    for name in GLOBAL_FILES:
        path = folder / name
        if path.is_file():
            try:
                return read_object(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError):  # swallow: an unreadable config offers no cleanup
                return {}
    return {}


def providers(document: dict) -> dict:
    """The `provider` object of a config; empty when missing or not an object."""
    value = document.get("provider")
    return value if isinstance(value, dict) else {}


def inline_key(block: object) -> bool:
    """True when a provider block holds an API key written out, not an `{env:...}` reference."""
    options = block.get("options") if isinstance(block, dict) else None
    key = options.get("apiKey") if isinstance(options, dict) else None
    return isinstance(key, str) and bool(key) and not key.startswith(ENV_REFERENCE)


def find_cleanup(project: dict, global_config: dict) -> Cleanup:
    """What the project config repeats from the global one, and its providers with inline keys."""
    ours, theirs = providers(project), providers(global_config)
    pointers = [pointer_of(["provider", name]) for name in ours if name in theirs]
    model = project.get("model")
    if model is not None and model == global_config.get("model"):
        pointers.append(pointer_of(["model"]))
    keys = tuple(name for name, block in ours.items() if inline_key(block))
    return Cleanup(tuple(pointers), keys)


def project_cleanup(project_text: str | None, environ: Mapping[str, str] = os.environ) -> Cleanup:
    """The cleanup of a project config text against this user's global config."""
    folder = global_folder(environ, Path.home())
    return find_cleanup(read_object(project_text), read_global(folder))

"""The permission set one install renders."""

from pathlib import Path

from agents_flow.config.model import Config
from agents_flow.install.kit_permissions import KitPermissions, kit_permissions


def test_launchers_use_the_install_python(kit: Path) -> None:
    permissions = kit_permissions(KitPermissions(kit, Config(), ("claude",), "python3"))
    launchers = [command for command in permissions.safe_commands if command.startswith("python3 ")]
    assert launchers
    assert all(command.startswith("python3 .claude/skills/") for command in launchers)

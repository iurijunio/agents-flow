"""Entry point: python scripts/agents_flow.py install|update|uninstall|status --target <dir>."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents_flow.install.commands.cli import main

if __name__ == "__main__":
    sys.exit(main())

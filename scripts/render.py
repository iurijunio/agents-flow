"""Entry point: python scripts/render.py --kit kit --target <dir> [--tools claude,codex,opencode]."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents_flow.cli import main

if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Interactive profile setup script."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from autopilotai.cli import _setup

if __name__ == "__main__":
    asyncio.run(_setup(None, None))

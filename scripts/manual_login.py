#!/usr/bin/env python3
"""Open browser for manual login to a job platform."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


async def main():
    platform = sys.argv[1] if len(sys.argv) > 1 else "linkedin"
    from autopilotai.cli import _login
    await _login(platform)


if __name__ == "__main__":
    asyncio.run(main())

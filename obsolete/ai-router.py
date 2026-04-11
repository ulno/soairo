#!/usr/bin/env python3
"""
Compatibility wrapper for legacy ai-router.py entrypoint.

This forwards execution to the unified `soairo` script in the same directory,
running it in router mode.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    soairo_path = script_dir / "soairo"

    if not soairo_path.is_file():
        sys.stderr.write(
            f"Compatibility wrapper error: missing target script: {soairo_path}\n"
        )
        return 1

    if not os.access(soairo_path, os.X_OK):
        sys.stderr.write(
            f"Compatibility wrapper error: target script is not executable: {soairo_path}\n"
        )
        return 1

    cmd = [str(soairo_path), "router", *sys.argv[1:]]
    try:
        completed = subprocess.run(cmd)
        return completed.returncode
    except KeyboardInterrupt:
        return 130
    except Exception as e:
        sys.stderr.write(f"Failed to launch soairo router: {e}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

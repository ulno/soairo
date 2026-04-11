#!/usr/bin/env python3
"""
Compatibility wrapper for the old ai-router-test.py entrypoint.

This forwards to:
    soairo status

Any additional arguments are passed through unchanged.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    argv = sys.argv[1:]

    # Prefer an installed soairo in PATH.
    soairo = shutil.which("soairo")

    # Fallback to a sibling script in the repository.
    if soairo is None:
        sibling = Path(__file__).resolve().parent / "soairo"
        if sibling.is_file():
            soairo = str(sibling)

    if soairo is None:
        sys.stderr.write(
            "soairo not found. Install it first or place the soairo script next to this wrapper.\n"
        )
        return 1

    cmd = [soairo, "status", *argv]

    try:
        completed = subprocess.run(cmd)
        return completed.returncode
    except KeyboardInterrupt:
        return 130
    except Exception as e:
        sys.stderr.write(f"Failed to run soairo status: {e}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

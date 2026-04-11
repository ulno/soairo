#!/usr/bin/env python3
"""
Deprecated legacy entrypoint.

This file is kept only as a short-term compatibility notice while the project
has moved from the old ai-router naming to the unified SOAIRO interface.

Use instead:
    soairo status

Other common replacements:
    soairo install
    soairo uninstall
    soairo list
    soairo local
    soairo remote
    soairo 0
    soairo 1
"""

from __future__ import annotations

import sys


def main() -> int:
    message = """\
ai-router-test.py has been retired.

Please use the new SOAIRO command instead:

  soairo status

Examples:
  soairo
  soairo status
  soairo list
  soairo local
  soairo remote
  soairo 0

This legacy file no longer forwards automatically.
"""
    sys.stderr.write(message)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

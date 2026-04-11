#!/usr/bin/env python3
"""
Deprecated legacy entrypoint for ai-router.py.

SOAIRO is now the canonical command and service interface.

This file is intentionally kept only as a retirement/deprecation notice so that
older references fail clearly and point users to the new command.

Use instead:
    soairo
    soairo status
    soairo list
    soairo install
    soairo uninstall
    soairo local
    soairo remote
    soairo router
"""

from __future__ import annotations

import sys
from pathlib import Path

DEPRECATION_MESSAGE = f"""\
ai-router.py has been retired.

SOAIRO is now the canonical interface.

Please use one of these instead:
  soairo
  soairo status
  soairo list
  soairo install
  soairo uninstall
  soairo local
  soairo remote
  soairo router

Migration notes:
  - config: ~/.config/soairo/config.toml
  - runtime state: ~/.local/share/soairo/
  - service: soairo.service

Legacy compatibility files, if still present, are for migration only.
See:
  {Path(__file__).resolve().parent / "README.md"}
  {Path(__file__).resolve().parent / "obsolete" / "README.md"}
"""


def main() -> int:
    sys.stderr.write(DEPRECATION_MESSAGE)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

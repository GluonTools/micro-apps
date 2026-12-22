#!/usr/bin/env python3
"""Open the graphical manager from a checkout: `uv run main.py`.

Installed with `uv tool install`, the same window is `micro-apps-gui`, and
`micro-apps --help` lists the command-line equivalents.
"""
import sys

from micro_apps.gui import main

if __name__ == "__main__":
    sys.exit(main())

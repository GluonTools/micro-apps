#!/usr/bin/env python3
"""Open the graphical manager from a checkout: `uv run main.py`.

Installed with `uv tool install`, the same window is `automatall-gui`, and
`automatall --help` lists the command-line equivalents.
"""
import sys

from automatall.gui import main

if __name__ == "__main__":
    sys.exit(main())

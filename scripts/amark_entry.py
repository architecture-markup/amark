"""Entry point for the standalone (PyInstaller) build.

The console-script entry point (`amark.cli:main`) can't be frozen directly, so this
tiny launcher imports the package and calls it. See scripts/build_binary.py.
"""
import sys

from amark.cli import main

if __name__ == "__main__":
    sys.exit(main())

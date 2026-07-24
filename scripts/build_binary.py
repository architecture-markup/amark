#!/usr/bin/env python3
"""Build a standalone `amark` executable with PyInstaller.

The result runs on machines with **no Python installed** - it bundles the
interpreter, PyYAML, and amark into a single file (`dist/amark` or `dist/amark.exe`).

Usage:
    python scripts/build_binary.py

PyInstaller does not cross-compile: run this on each target OS (Windows, macOS,
Linux) to get that OS's binary. It installs nothing: the current environment
must hold exactly the pinned set (`pip install --require-hashes -r
requirements-build.txt`), or use scripts/build_binary_isolated.sh.
"""
from __future__ import annotations

import re
import subprocess
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTRY = ROOT / "scripts" / "amark_entry.py"
DIST = ROOT / "dist"


PIN = re.compile(r'^([A-Za-z0-9._-]+)==(\S+?)(?:\s*;\s*sys_platform == "(\w+)")?\s*\\?$')


def _check_pins() -> None:
    """Exit unless every pin in requirements-build.txt for this OS is installed."""
    wrong = []
    for line in (ROOT / "requirements-build.txt").read_text(encoding="utf-8").splitlines():
        match = PIN.match(line)
        if not match or match.group(3) not in (None, sys.platform):
            continue
        name, pinned = match.group(1), match.group(2)
        try:
            installed = metadata.version(name)
        except metadata.PackageNotFoundError:
            installed = "missing"
        if installed != pinned:
            wrong.append(f"{name} {installed} (pinned {pinned})")
    if wrong:
        sys.exit("Build environment does not match requirements-build.txt: "
                 + ", ".join(wrong) + "\nRun: pip install --require-hashes -r "
                 "requirements-build.txt, or use scripts/build_binary_isolated.sh.")


def build() -> Path:
    _check_pins()
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--name", "amark",
        "--paths", str(ROOT / "src"),
        "--hidden-import", "yaml",
        "--distpath", str(DIST),
        "--workpath", str(ROOT / "build" / "pyinstaller"),
        "--specpath", str(ROOT / "build"),
        "--noconfirm",
        "--clean",
        str(ENTRY),
    ]
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)
    exe = DIST / ("amark.exe" if sys.platform.startswith("win") else "amark")
    return exe


def main() -> int:
    exe = build()
    if not exe.exists():
        print("Build finished but the binary was not found.", file=sys.stderr)
        return 1
    size_kb = exe.stat().st_size // 1024
    print(f"\nBuilt {exe} ({size_kb} KB)")
    print(f"It needs no Python to run. Try:  {exe} scan .")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

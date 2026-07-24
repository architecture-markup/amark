#!/usr/bin/env python3
"""Start a release: check the release metadata, then create and push the tag.

Pushing a `v*` tag starts the release workflows (.github/workflows/release.yml
and publish.yml), which test, build and upload every asset. This script builds
and uploads nothing itself.

Usage:
    python scripts/release.py v0.1.0
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from check_release import check_versions

ROOT = Path(__file__).resolve().parent.parent


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=ROOT)


def _git_push(args: list[str]) -> list[str]:
    # On Windows, use the native SSL backend so pushes work behind corporate proxies.
    prefix = ["git"]
    if sys.platform.startswith("win"):
        prefix += ["-c", "http.sslBackend=schannel"]
    return prefix + ["push", *args]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("tag", help="release tag, e.g. v0.1.0")
    args = parser.parse_args()

    try:
        check_versions(tag=args.tag)
    except ValueError as exc:
        parser.error(str(exc))
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT).strip():
        parser.error("commit or stash working-tree changes before releasing")

    run(["git", "tag", args.tag])
    run(_git_push(["origin", args.tag]))
    print(f"\nPushed {args.tag}; the release workflows build and publish it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

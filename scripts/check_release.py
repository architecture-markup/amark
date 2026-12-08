#!/usr/bin/env python3
"""Read-only release preflight: package versions and the optional Git tag agree.

The Homebrew and npm checksums are filled in only after the release workflow has
built the binaries, so placeholders there are reported but do not fail the check.
"""
import argparse
import json
import re
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent


def check_versions(root=ROOT, tag=None):
    def version_in(path, pattern):
        match = re.search(pattern, (root / path).read_text(encoding="utf-8"), re.MULTILINE)
        if not match:
            raise ValueError(f"cannot find version in {path}")
        return match.group(1)

    versions = {
        "pyproject.toml": version_in("pyproject.toml", r'^version = "([^"]+)"'),
        "npm": json.loads((root / "packaging/npm/package.json").read_text())["version"],
        "NuGet": ElementTree.parse(root / "packaging/nuget/Amark.csproj").findtext(".//Version"),
        "Homebrew": version_in("packaging/homebrew/amark.rb", r'^  version "([^"]+)"'),
        "Gemini extension": json.loads((root / "gemini-extension.json").read_text())["version"],
    }
    version = versions["pyproject.toml"]
    if len(set(versions.values())) != 1:
        raise ValueError("package versions differ: " + ", ".join(f"{k}={v}" for k, v in versions.items()))
    if tag is not None and tag != "v" + version:
        raise ValueError(f"tag {tag!r} does not match package version v{version}")
    formula = (root / "packaging/homebrew/amark.rb").read_text()
    if any(value != version for value in re.findall(r"/releases/download/v([^/]+)/", formula)):
        raise ValueError("Homebrew download URLs do not match the package version")
    return version


def placeholder_checksums(root=ROOT):
    """Packaging files whose binary checksums are still placeholders."""
    files = {"packaging/homebrew/amark.rb": r'sha256 "0{64}"',
             "packaging/npm/install.js": r'sha256: "REPLACE'}
    return [path for path, pattern in files.items()
            if re.search(pattern, (root / path).read_text(encoding="utf-8"))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", nargs="?", help="expected Git tag, e.g. v0.1.0")
    args = parser.parse_args()
    try:
        version = check_versions(tag=args.tag)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")
    print(f"Release versions consistent: {version}")
    for path in placeholder_checksums():
        print(f"note: {path} has placeholder checksums; fill them from the "
              "release's .sha256 assets before publishing that package")


if __name__ == "__main__":
    main()

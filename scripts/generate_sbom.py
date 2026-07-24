#!/usr/bin/env python3
"""Generate a CycloneDX 1.5 SBOM for the standalone amark binary.

Stdlib-only by design (see the dependency policy in CLAUDE.md): the dependency
tree is one runtime library, so the SBOM is small enough to emit directly
instead of pulling in the CycloneDX toolchain as a build dependency.

The SBOM describes what is *inside* a PyInstaller one-file binary built from
the current environment: amark itself, PyYAML, the embedded CPython runtime,
and the PyInstaller bootloader. Versions are read from the environment that
builds the binary, so run this in the same environment as build_binary.py
(release.yml does).

Usage:
    python scripts/generate_sbom.py                       # dist/amark.cdx.json
    python scripts/generate_sbom.py -o out/amark-windows.exe.cdx.json
"""
from __future__ import annotations

import argparse
import json
import platform
import re
import sys
import uuid
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _version(dist_name: str) -> str:
    """Installed version of a distribution, or '' if it is not installed."""
    try:
        return metadata.version(dist_name)
    except metadata.PackageNotFoundError:
        return ""


def _amark_version() -> str:
    """amark's version: installed metadata, else the pyproject.toml value."""
    installed = _version("amark")
    if installed:
        return installed
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    return match.group(1) if match else "0"


def _component(
    name: str, version: str, purl: str, license_id: str, description: str
) -> dict:
    return {
        "type": "library",
        "bom-ref": purl,
        "name": name,
        "version": version,
        "purl": purl,
        # CycloneDX 1.5 takes a single SPDX id as license.id and a compound
        # SPDX expression (e.g. "X WITH Y") as expression.
        "licenses": ([{"expression": license_id}] if " " in license_id
                     else [{"license": {"id": license_id}}]),
        "description": description,
    }


def build_sbom() -> dict:
    amark_version = _amark_version()
    pyyaml_version = _version("PyYAML")
    pyinstaller_version = _version("pyinstaller")
    python_version = platform.python_version()

    amark_ref = f"pkg:pypi/amark@{amark_version}"
    components = [
        _component(
            "PyYAML", pyyaml_version, f"pkg:pypi/pyyaml@{pyyaml_version}",
            "MIT", "YAML parser (amark's only runtime dependency); its wheel "
            "embeds the libyaml C extension.",
        ),
        _component(
            "CPython", python_version, f"pkg:generic/cpython@{python_version}",
            "PSF-2.0", "Python runtime embedded in the standalone binary.",
        ),
    ]
    if pyinstaller_version:
        components.append(_component(
            "PyInstaller bootloader", pyinstaller_version,
            f"pkg:pypi/pyinstaller@{pyinstaller_version}",
            "GPL-2.0-or-later WITH Bootloader-exception",
            "One-file launcher stub embedded in the binary (the exception "
            "permits distribution with any license).",
        ))

    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tools": [{
                "vendor": "Wolfberry AB",
                "name": "generate_sbom.py",
                "version": amark_version,
            }],
            "component": {
                "type": "application",
                "bom-ref": amark_ref,
                "name": "amark",
                "version": amark_version,
                "purl": amark_ref,
                "licenses": [{"license": {"id": "MIT"}}],
                "description": "Architecture Markup reference CLI, standalone "
                               "binary (no Python required on the target).",
            },
        },
        "components": components,
        "dependencies": [
            {"ref": amark_ref,
             "dependsOn": [f"pkg:pypi/pyyaml@{pyyaml_version}",
                           f"pkg:generic/cpython@{python_version}"]},
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-o", "--output", default=str(ROOT / "dist" / "amark.cdx.json"),
        help="output path (default: dist/amark.cdx.json)",
    )
    args = parser.parse_args()

    sbom = build_sbom()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(sbom, indent=2) + "\n", encoding="utf-8")

    names = ", ".join(f"{c['name']} {c['version']}" for c in sbom["components"])
    print(f"Wrote SBOM to {output} (amark {sbom['metadata']['component']['version']}; {names})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

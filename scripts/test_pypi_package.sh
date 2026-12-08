#!/usr/bin/env bash
# Install the published amark package from PyPI in a clean container and test it.
# Usage: ./scripts/test_pypi_package.sh [VERSION]   (default: latest on PyPI)
# The repo is mounted read-only. Only the tests and samples are used from it, the
# code under test is always the installed wheel, never src/.
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# Same digest-pinned base as the Dockerfile.
IMAGE="python:3.14-slim@sha256:cea0e6040540fb2b965b6e7fb5ffa00871e632eef63719f0ea54bca189ce14a6"

case "${1:-}" in
  -h|--help) sed -n '2,5p' "$0"; exit 0 ;;
esac
VERSION=${1:-$(curl -fsS https://pypi.org/pypi/amark/json \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["info"]["version"])')}
echo "Testing amark $VERSION from PyPI"

docker run --rm --user 10001:10001 -e HOME=/tmp -e VERSION="$VERSION" \
  -v "$ROOT:/repo:ro" -w /tmp "$IMAGE" bash -euo pipefail -c '
    python -m venv /tmp/venv
    export PATH=/tmp/venv/bin:$PATH
    pip install --disable-pip-version-check --no-cache-dir --quiet --index-url https://pypi.org/simple "amark==$VERSION"

    step() { echo; echo "== $*"; }

    step "installed package"
    python -c "import amark, importlib.metadata as m; print(m.version(\"amark\"), amark.__file__)"
    [ "$(python -c "import importlib.metadata as m; print(m.version(\"amark\"))")" = "$VERSION" ]
    python -c "import amark,sys; sys.exit(not amark.__file__.startswith(\"/tmp/venv/\"))"

    step "scan samples"
    amark scan /repo/samples | tail -3
    amark scan --format json -q /repo/samples \
      | python -c "import json,sys; n=len(json.load(sys.stdin)); print(n, \"artifacts\"); sys.exit(n == 0)"

    step "validate --strict samples"
    amark validate --strict /repo/samples | tail -3

    step "c4 samples (writes under /tmp)"
    amark c4 /repo/samples >/dev/null
    ls -l /tmp/docs/architecture-markup/

    step "a file argument is exit 2"
    rc=0; amark scan /repo/README.md >/dev/null 2>&1 || rc=$?
    [ "$rc" -eq 2 ] || { echo "expected exit 2, got $rc"; exit 1; }
    echo ok

    step "unit tests against the installed package"
    python -m unittest discover -s /repo/tests
  '
echo
echo "PASS: amark $VERSION from PyPI"

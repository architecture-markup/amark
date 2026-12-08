#!/usr/bin/env bash
# Build for this machine using pinned dependencies in a temporary environment.
# Usage: ./scripts/build_binary_isolated.sh [-o OUTDIR]
# The environment, downloads, build log and executable stay under OUTDIR.
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
OUT=""
while [ $# -gt 0 ]; do
  case "$1" in
    -o|--out)
      [ $# -ge 2 ] || { echo "$1 needs a directory" >&2; exit 2; }
      OUT=$2; shift 2 ;;
    -h|--help) sed -n '2,4p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
OUT=${OUT:-$(mktemp -d "${TMPDIR:-/tmp}/amark-build.XXXXXX")}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)

# pip selects wheels for this interpreter/OS/architecture and installs the full
# pinned set, including PyYAML and platform-specific PyInstaller dependencies.
# Never unpack an arbitrary fallback wheel or borrow packages from the host.
python3 -m venv "$OUT/venv"
PYTHON="$OUT/venv/bin/python"
[ -x "$PYTHON" ] || PYTHON="$OUT/venv/Scripts/python.exe"
"$PYTHON" -m pip install --disable-pip-version-check --no-cache-dir --require-hashes -r "$ROOT/requirements-build.txt"

PYTHONPATH="$ROOT/src" "$PYTHON" -m unittest discover -s "$ROOT/tests"
PYTHONPATH="$ROOT/src" "$PYTHON" -m PyInstaller \
  --onefile --name amark --noconfirm \
  --distpath "$OUT/dist" --workpath "$OUT/work" --specpath "$OUT" \
  --paths "$ROOT/src" --hidden-import yaml \
  "$ROOT/scripts/amark_entry.py" >"$OUT/build.log" 2>&1 \
  || { echo "build failed - see $OUT/build.log" >&2; exit 1; }

BIN="$OUT/dist/amark"
[ -f "$BIN.exe" ] && BIN="$BIN.exe"
mkdir -p "$OUT/smoke"
printf -- '---\namark-id: BE-SMOKE\namark-kind: backend\n---\n' > "$OUT/smoke/service.md"
env -i "$BIN" validate --strict "$OUT/smoke" -q
env -i "$BIN" validate --strict "$ROOT/samples" -q

echo "built: $BIN"
"$PYTHON" - "$BIN" <<'PY'
import hashlib, pathlib, sys
path = pathlib.Path(sys.argv[1])
print(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
PY

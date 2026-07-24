# Contributing to Architecture Markup

This repository is lightweight and Docker-first: you can run everything without
installing Python packages on the host.

## Getting started

```bash
make build      # build the Docker image
make scan       # scan this repository
make validate   # validate this repository's metadata
make test       # run the tests
```

With Python and the pinned runtime dependency installed, `make verify` runs the
tests, checks distribution versions, and strictly validates this repository and
the sample corpus. It uses `src/` directly, so it checks your working tree, not
an installed copy.

## Standalone binary

To build one executable that bundles the interpreter, PyYAML, and amark with
PyInstaller:

```bash
pip install --require-hashes -r requirements-build.txt
make binary                     # or: python scripts/build_binary.py
```

This produces `dist/amark` (`dist/amark.exe` on Windows), which runs without
Python, for example `./dist/amark scan .`. PyInstaller does not cross-compile, so
build once per target OS.

`./scripts/build_binary_isolated.sh` keeps dependencies and output outside your
checkout. It uses a temporary virtual environment, runs the tests, and checks the
executable with an empty environment.

## Releases

`make release TAG=vX.Y.Z` checks metadata and pushes the tag. CI builds the
binaries and GHCR image after approval in the `release` environment and
publishes to PyPI from the `pypi` environment. npm, Homebrew and NuGet are manual (see `packaging/`).

## Dependency policy

- Keep third-party dependencies to a minimum.
- Prefer well-known open-source libraries with transparent maintenance.
- Document each new dependency and why it is safe to include.
- Pin exactly with hashes (see [SECURITY.md](SECURITY.md#supply-chain-hardening)).
- Adopt a pinned version only after it has been public for at least 7 days.

## Pull requests

- Describe the problem and the change in a few sentences.
- Name the spec section the change affects, if any.
- Add tests for new behavior.
- Keep the scope narrow and the implementation simple.
- CI runs the tests and `amark validate` on every push and pull request
  (`.github/workflows/ci.yml`). Keep it green.
- Keep repository metadata and docs in sync.

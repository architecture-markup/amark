# AGENTS.md

This repository holds the Architecture Markup (AMARK) specification and its reference CLI.

## Start here
- [docs/architecture-markup-spec.md](docs/architecture-markup-spec.md): the normative source of
  truth. The [primer](docs/architecture-markup-primer.md) is non-normative.
- [README.md](README.md)
- The reference CLI (`amark`) is in `src/amark/`. Its tests are in `tests/`, and the Makefile
  and Dockerfile are in the repository root.

## Conventions
- Keep changes small. Prefer a simple, minimal implementation.
- When you change format behavior, update the spec first, then the code, samples and examples.
- Keep the spec, README, samples and implementation consistent.
- Write the spec in plain language that humans and AI agents can read. Show behavior with
  examples.
- Build and test: `make build`, `make test`, or `python -m unittest discover -s tests`. See
  CONTRIBUTING.md and CLAUDE.md.

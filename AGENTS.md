# AGENTS.md

This repository holds the Architecture Markup (AMARK) specification and its reference CLI.

## Start here
- [docs/architecture-markup-spec.md](docs/architecture-markup-spec.md): the normative source of truth. The [primer](docs/architecture-markup-primer.md) is non-normative.
- [README.md](README.md)
- The reference CLI (`amark`) lives under `src/amark/`, with tests, a Makefile and a Dockerfile.

## Conventions
- Keep changes small and incremental. Prefer a simple, minimal implementation over heavy architecture.
- When you change format behavior, update the spec first, then the code, samples and examples.
- Keep the spec, README, samples and implementation consistent.
- Keep the spec's tone lightweight, human-readable and AI-friendly. Document behavior with examples rather than abstract language.
- Build and test: `make build`, `make test`, or `python -m unittest discover -s tests`. See CONTRIBUTING.md and CLAUDE.md.

# Architecture Markup

Architecture Markup (AMARK) is a lightweight specification for making a Git
repository self-describing. It adds small pieces of metadata to existing files
so humans and AI agents can understand architecture, relationships, and
ownership.

## Try it from a source checkout

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-pinned.txt
python -m pip install --no-deps .
amark init /tmp/amark-demo
amark validate --strict /tmp/amark-demo
amark c4 /tmp/amark-demo -o /tmp/amark-demo/architecture.md
```

On Windows, activate with `.venv\Scripts\Activate.ps1` and choose a local demo
directory instead of `/tmp/amark-demo`. `init` preserves existing files. Replace
the sample system description and add component definitions and `contains:` links
as the model grows. See the [CLI guide](docs/cli-guide.md) for exit codes, output
locations, imports, and the multi-repository validation workflow. To run in Docker
or build a standalone binary, see [CONTRIBUTING.md](CONTRIBUTING.md).

The validator checks the declared metadata. It cannot prove that the metadata
matches running code or discover dependencies that have not been declared.

## What this repository contains
- The normative specification: [docs/architecture-markup-spec.md](docs/architecture-markup-spec.md)
- A friendly, non-normative introduction: [docs/architecture-markup-primer.md](docs/architecture-markup-primer.md)
- How AMARK relates to Backstage, EA tools, C4 tooling, and AI agents ("don't we already have this?"): [docs/architecture-markup-positioning.md](docs/architecture-markup-positioning.md)
- Task instructions for an AI agent (point your agent at the raw URL in the file's header): [docs/architecture-markup-agent-instructions.md](docs/architecture-markup-agent-instructions.md), or the one-page [cheat sheet](docs/architecture-markup-cheatsheet.md). These two paths are stable and will not move.
- A practical guide for marking up many repositories: [docs/multi-repo-adoption-guide.md](docs/multi-repo-adoption-guide.md)
- A Claude Code skill that onboards a repo, or a directory of cloned repos, onto AMARK and generates a C4 document: [skills/introduce-amark/SKILL.md](skills/introduce-amark/SKILL.md). Install it as a plugin with `/plugin install amark --marketplace architecture-markup/amark`, then run `/amark:introduce-amark`.
- A starter template for a central catalog repository (external & shared artifacts): [templates/architecture-catalog/](templates/architecture-catalog/)
- Domain profiles mapping AMARK onto TOGAF, ArchiMate, C4, 4+1, SysML, Azure, AWS, GCP, and Backstage: [docs/profiles/](docs/profiles/)
- How to contribute, build, and run the tests: [CONTRIBUTING.md](CONTRIBUTING.md). Agent guidance: [AGENTS.md](AGENTS.md)

## Status
- Specification: v1.55 (Stable).
- Reference CLI (`amark`): `init`, `scan`, `validate`, `graph`, `c4`, `impact` (what breaks if this changes?), `tech` (technology inventory from `amark-technology`), cross-repo `merge`, `export` (ArchiMate Model Exchange File or a Backstage catalog), and `import` (an existing Backstage catalog). No release has been published yet. Install from a source checkout as above.

## Backing
Architecture Markup is backed by [Wolfberry AB](https://wolfberry.se).

## License
MIT. See [LICENSE](LICENSE). Copyright (c) 2026 Wolfberry AB.

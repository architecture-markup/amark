# Architecture Markup

Architecture Markup (AMARK) is a specification for small pieces of metadata in the existing
files of a Git repository. Humans and AI agents read the metadata to learn the repository's
architecture, relationships, and ownership.

## Install

```bash
pipx install amark
```

Or run `python -m pip install amark` in a virtual environment. Then try it:

```bash
amark init /tmp/amark-demo
amark validate --strict /tmp/amark-demo
amark c4 /tmp/amark-demo -o /tmp/amark-demo/architecture.md
```

On Windows, choose a local demo directory instead of `/tmp/amark-demo`. `init`
preserves existing files. Replace the sample system description and add component
definitions and `contains:` links as the model grows. The
[CLI guide](https://github.com/architecture-markup/amark/blob/main/docs/cli-guide.md)
describes exit codes, output locations, imports, and the multi-repository validation
workflow. To run in Docker or build a standalone binary, see
[CONTRIBUTING.md](https://github.com/architecture-markup/amark/blob/main/CONTRIBUTING.md).

To install from a source checkout instead, with the pinned dependencies:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-pinned.txt
python -m pip install --no-deps .
```

On Windows, activate with `.venv\Scripts\Activate.ps1`.

The validator checks the declared metadata. It cannot prove that the metadata
matches running code or discover dependencies that have not been declared.

## What this repository contains
- The normative specification:
  [docs/architecture-markup-spec.md](https://github.com/architecture-markup/amark/blob/main/docs/architecture-markup-spec.md)
- A non-normative introduction:
  [docs/architecture-markup-primer.md](https://github.com/architecture-markup/amark/blob/main/docs/architecture-markup-primer.md)
- How AMARK relates to Backstage, EA tools, C4 tooling, and AI agents:
  [docs/architecture-markup-positioning.md](https://github.com/architecture-markup/amark/blob/main/docs/architecture-markup-positioning.md)
- Task instructions for an AI agent (point your agent at the raw URL in the file's header):
  [docs/architecture-markup-agent-instructions.md](https://github.com/architecture-markup/amark/blob/main/docs/architecture-markup-agent-instructions.md),
  or the one-page
  [cheat sheet](https://github.com/architecture-markup/amark/blob/main/docs/architecture-markup-cheatsheet.md).
  The paths of these two files will not change.
- A guide for marking up many repositories:
  [docs/multi-repo-adoption-guide.md](https://github.com/architecture-markup/amark/blob/main/docs/multi-repo-adoption-guide.md)
- An agent skill that adds AMARK metadata to a repo, or to a directory of cloned repos, and
  generates a C4 document:
  [skills/introduce-amark/SKILL.md](https://github.com/architecture-markup/amark/blob/main/skills/introduce-amark/SKILL.md).
  Install it in your agent, then run `/amark:introduce-amark` in Claude Code or ask the agent
  to introduce Architecture Markup:
  - Claude Code: `/plugin install amark --marketplace architecture-markup/amark`
  - Copilot CLI: `copilot plugin marketplace add architecture-markup/amark`, then `copilot plugin install amark@amark`
  - Codex: `codex plugin marketplace add architecture-markup/amark`, then `codex plugin add amark@amark`
  - Gemini CLI: `gemini extensions install https://github.com/architecture-markup/amark`
- A starter template for a central catalog repository (external & shared artifacts):
  [templates/architecture-catalog/](https://github.com/architecture-markup/amark/blob/main/templates/architecture-catalog/)
- Domain profiles mapping AMARK onto TOGAF, ArchiMate, C4, 4+1, SysML, Azure, AWS, GCP, and
  Backstage: [docs/profiles/](https://github.com/architecture-markup/amark/blob/main/docs/profiles/)
- How to contribute, build, and run the tests:
  [CONTRIBUTING.md](https://github.com/architecture-markup/amark/blob/main/CONTRIBUTING.md).
  Agent guidance: [AGENTS.md](https://github.com/architecture-markup/amark/blob/main/AGENTS.md)

## Status
- Specification: v1.55 (Stable).
- Reference CLI (`amark`): `init`, `scan`, `validate`, `graph`, `c4`, `impact` (what breaks if
  this changes?), `tech` (technology inventory from `amark-technology`), cross-repo `merge`,
  `export` (ArchiMate Model Exchange File or a Backstage catalog), and `import` (an existing
  Backstage catalog).

## Backing
Architecture Markup is backed by [Wolfberry AB](https://wolfberry.se).

## License
MIT. See [LICENSE](https://github.com/architecture-markup/amark/blob/main/LICENSE). Copyright (c) 2026 Wolfberry AB.

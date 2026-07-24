---
name: introduce-amark
description: Introduce Architecture Markup (AMARK) to the current repository, or to every repository in a directory of cloned repositories, by reading code and documentation, adding id/kind/links metadata, validating it, then generating a C4 Model architecture document (Mermaid C4). Use when a user asks to "introduce Architecture Markup", "mark up this repo", "document all our repositories", or "generate a C4 architecture document".
---

# Introduce Architecture Markup

This skill onboards a repository onto **Architecture Markup (AMARK)** and produces a
C4 Model architecture document. Run the four phases in order. Do not skip validation.

If the current directory is not a Git repository but contains several, follow
[Many repositories](#many-repositories) instead.

## The model

Read the agent instructions before you start:
`https://raw.githubusercontent.com/architecture-markup/amark/main/docs/architecture-markup-agent-instructions.md`
(in this repository: `docs/architecture-markup-agent-instructions.md`). They hold
the fields, the id prefixes and kinds, the relationship vocabulary, the rule for
embedding the system code in ids, and where metadata may live.

What this skill adds:

- Source files carry an identity marker only
  (`# amark:id=BE-COMMERCE-ORDERS`). Put the links in one Markdown architecture
  file per component.
- `amark` reads only the metadata you write. It infers no links from code or
  config, so author every architectural link from what you read.
- Leave out package and import dependencies. They are out of scope for
  hand-written metadata (spec Section 1).

## Phase 1: Read and understand the repository

1. Read the README, existing docs, and top-level config (build files, IaC,
   `appsettings`/`.env` samples, CI pipelines, connection strings, API clients).
2. Identify the artifacts: the system itself, its backend/frontend components,
   the APIs it exposes, the APIs/databases it consumes, its deploy pipelines and
   IaC templates (kind `pipeline`), and any external systems or shared resources
   (for example Key Vault, ServiceNow, Intune).
3. For each dependency, decide the correct relationship and target id. Toward an
   `API-` artifact, use `consumes`. For external/shared targets, reuse the
   canonical ids if the org has a catalog repo. Otherwise propose sensible ones
   and note them for the user.

## Phase 2: Introduce the markup

1. Add an `amark:id=` marker near the top of each component's main entry-point
   source file(s).
2. Give each component full front matter in one Markdown file. If the
   repository already has a document per component, add it there. Otherwise
   create one file per component under `architecture/components/`. Example:

   ```markdown
   ---
   amark-id: BE-COMMERCE-ORDERS
   amark-kind: backend
   amark-text: Handles the order lifecycle
   amark-owner: <team>
   amark-links:
     - exposes:API-COMMERCE-ORDERS
     - consumes:API-COMMERCE-CUSTOMERS
     - persists_to:DB-COMMERCE-ORDERS
     - reads_secrets_from:KV-SHARED-PROD
     - integrates_with:EXT-SERVICENOW
   ---

   # Orders Service
   ```

3. Add a `SYS-` artifact for the repository's system in the root `README.md`, plus `API-`/`DB-` artifacts
   for surfaces this repo owns. Reference (do not redefine) artifacts owned by
   other repos or the catalog. On `DB-`/`QUE-`/`STG-`/`EXT-` artifacts you
   define, record the platform with `amark-technology` (e.g. `postgres-16`)
   when the repo's config makes it clear.

## Phase 3: Validate

Run the validator and fix every error before continuing (missing `id`, invalid
id grammar, id collision, malformed link). Fix warnings about unregistered names.
Dangling links and ids with no `kind` are expected when the target is defined in
another repository:

```bash
amark validate .
```

If `amark` is not installed, tell the user how to install it and continue only
after the markup is checked by hand.

## Phase 4: Generate the C4 document

Generate the document from the metadata:

```bash
amark c4 .    # writes docs/architecture-markup/architecture-c4.md
```

The generator emits a System Context diagram and one Container diagram per
system, with each system's `contains` members inside a `System_Boundary`.
Undefined link targets render as external nodes. Element descriptions come from
`amark-text`. The file carries `amark-generated-by` and the next run overwrites
it: improve the metadata and regenerate instead of editing the output.

If `amark` is not runnable, write Mermaid C4 by hand using the mapping in the C4 profile:
`https://raw.githubusercontent.com/architecture-markup/amark/main/docs/profiles/c4.md`.

## Many repositories

Run from a directory whose subdirectories are the cloned repositories. Commit
nothing. Each team reviews its own repository.

1. If `amark` is missing, tell the user how to install it
   (`pip install git+https://github.com/architecture-markup/amark`) and wait.
2. Skim every repository, then create `architecture-catalog/` from the catalog
   template (`templates/architecture-catalog/` in the AMARK repository). In its
   ADR-0001, reserve one short code per system in the system-code table (do not
   define `SYS-` ids there). Add one stub per shared or external artifact
   (`EXT-`, `KV-`, and shared `DB-`, `QUE-` and `STG-`). Remove the template's
   example stubs that nothing uses. Add an `.amarkignore` at the root that
   excludes each repository's fixtures and samples (for example `*/samples/`).
3. For each repository, start a new subagent that runs Phases 1-3 there. It reads
   `architecture-catalog/` first, uses its ids and lists uncertain links in
   `architecture/REVIEW.md`. It does not write to the catalog. It replies with
   any shared id it needed but did not find, and you add that stub to the
   catalog. Record each finished repository in `progress.md` so an interrupted
   run can resume.
4. Run `amark validate --strict .` from the root and fix errors until it passes,
   then `amark c4 . --out-dir architecture-catalog/docs/architecture-markup`.
5. Summarize: systems and artifacts found, the review items per repository, and
   artifacts with no `amark-owner`.

## Finish

Summarize for the user: which artifacts you tagged, which external/shared ids you
reused vs. proposed, the validation result, and the path to the generated C4
document. Flag any dependency you were unsure about so a human can confirm it.

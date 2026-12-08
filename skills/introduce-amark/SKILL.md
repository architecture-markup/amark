---
name: introduce-amark
description: Introduce Architecture Markup (AMARK) to the current repository, or to every repository in a directory of cloned repositories, by reading code and documentation, adding id/kind/links metadata, validating it, then generating a C4 Model architecture document (Mermaid C4). Use when a user asks to "introduce Architecture Markup", "mark up this repo", "document all our repositories", or "generate a C4 architecture document".
---

# Introduce Architecture Markup

This skill adds **Architecture Markup (AMARK)** metadata to a repository and generates a
C4 Model architecture document. Run the four phases in order. Do not skip validation.

If the current directory is not a Git repository but contains several, follow
[Many repositories](#many-repositories) instead.

## The model

Read the agent instructions before you start:
`https://raw.githubusercontent.com/architecture-markup/amark/main/docs/architecture-markup-agent-instructions.md`
(in the AMARK repository: `docs/architecture-markup-agent-instructions.md`). They
list the fields, the id prefixes and kinds, the relationships, the rule for
embedding the system code in ids, and the files that can hold metadata.

What this skill adds:

- Source files get an identity marker only
  (`# amark:id=BE-COMMERCE-ORDERS`). Put the definitions and links in one
  architecture file (Phase 2).
- `amark` reads only the metadata you write. It infers no links from code or
  config, so write every architectural link from what you read.
- Leave out package and import dependencies. They are out of scope for
  hand-written metadata (spec Section 1).

## Phase 1: Read and understand the repository

1. Read the README, existing docs, and top-level config (build files, IaC,
   `appsettings`/`.env` samples, CI pipelines, connection strings, API clients).
2. Identify the artifacts: the system itself, its backend/frontend components,
   the APIs it exposes, the APIs/databases it consumes, and any external systems
   or shared resources (for example Key Vault, ServiceNow, Intune). Leave out CI
   and deploy pipelines. They are delivery, not architecture. Leave out
   monitoring, logging and telemetry (for example Application Insights, Log
   Analytics). They are operations.
3. For each dependency, decide the correct relationship and target id. Toward an
   `API-` artifact, use `consumes`. If the user names a catalog, read its
   `amark-rules.md`, `systems.md` and `externals/` first. Follow
   `amark-rules.md` where it differs from this skill. Reuse the catalog's codes
   and ids. Without a catalog, propose ids and list them for the user.

## Phase 2: Introduce the markup

1. Add an `amark:id=` marker in a comment near the top of each component's
   entry-point file, in the language's comment syntax (`Program.cs`,
   `main.go`, `app.py`, `index.ts`). Insert it on its own line and leave the
   rest of the file unchanged. If the component has no file that takes
   comments, add no marker. Its definition in the architecture file (step 2) is
   enough.
2. Write all artifacts to `docs/architecture/architecture-markup.md`, as a list under
   `amark-artifacts` in the front matter, with a blank line between entries:
   - First the `SYS-` artifact, then components, then the `API-`, `DB-`,
     `QUE-` and `STG-` artifacts the repository owns.
   - Do not redefine artifacts owned by other repositories or the catalog.
     Only link to them.
   - A shared Key Vault, database, queue or storage (`KV-`, `DB-`, `QUE-`,
     `STG-`) is defined only in the repository whose IaC creates it.
   - Set `amark-technology` (`postgres-16`) on `DB-`, `QUE-`, `STG-` and `EXT-`
     when the config shows it.
   - Below the front matter: two or three sentences on how the parts work
     together, and a link to the C4 file from Phase 4. No table of artifacts.

   Folder:
   - Use the existing docs folder in any spelling (`Docs/`, `doc/`), else
     `documentation/` or `Documentation/`, else create `docs/`.
   - Reuse an existing `architecture/` folder in any letter case. No
     subfolders.

   Existing files:
   - A file with `amark-id`, `amark-artifacts` or `amark-generated-by` in its
     front matter is AMARK's. Update it. Never change other files.
   - If `architecture/` has one AMARK file per artifact from an earlier run,
     ask the user: keep one file per artifact, or merge into
     `architecture-markup.md` and delete the old files. Replace an earlier
     `architecture/generated/architecture-c4.md` with
     `architecture/architecture-markup-c4.md` and delete `generated/`.

   One file per artifact only when the user asks: name each file after its id
   in lower case (`be-commerce-orders.md`), with `amark-id` and `amark-kind` at
   the top of its front matter.

   Example:

   ```markdown
   ---
   amark-artifacts:
     - amark-id: SYS-COMMERCE
       amark-kind: system
       amark-text: Takes and fulfils customer orders
       amark-owner: <team>
       amark-links:
         - contains:BE-COMMERCE-ORDERS

     - amark-id: BE-COMMERCE-ORDERS
       amark-kind: backend
       amark-text: Handles the order lifecycle
       amark-owner: <team>
       amark-links:
         - exposes:API-COMMERCE-ORDERS
         - consumes:API-COMMERCE-CUSTOMERS
         - persists_to:DB-COMMERCE-ORDERS
         - reads_secrets_from:KV-SHARED-PROD
         - integrates_with:EXT-SERVICENOW

     - amark-id: API-COMMERCE-ORDERS
       amark-kind: api
       amark-text: REST API for orders
   ---

   # Commerce architecture

   The orders service takes orders through its REST API and stores them in
   the orders database. See the [C4 diagrams](architecture-markup-c4.md).
   ```

3. An IaC file that creates a resource (Bicep, Terraform, CloudFormation,
   Pulumi, Kubernetes) gets only the `amark:id=` marker of that resource, in a
   comment, with the same id as its definition. A file format without comments
   (JSON) gets no markup. CI and pipeline files (`azure-pipelines.yml`, GitHub
   workflows) get no markup.
4. If the user named a catalog, update it in the same run:
   - Add a row for the system to `systems.md` if its code is missing.
   - Add a stub in `externals/` for each `EXT-` id this repository links to and
     the catalog lacks, in the form of the existing stubs.
   - Add nothing else. Commit nothing, and list the changes for the user to
     review.
   - In [Many repositories](#many-repositories) mode, only the coordinating
     agent writes to the catalog.

## Phase 3: Validate

Run `git diff` on every existing file you changed. Each diff must add only the
marker or front matter lines. Restore anything else you changed by mistake, such
as a removed space.

Run the validator and fix every error before continuing (missing `id`, invalid
id grammar, id collision, malformed link). Fix warnings about unregistered names.
Dangling links and ids with no `kind` are expected when the target is defined in
another repository:

```bash
amark validate .
amark validate <catalog>   # when you updated a catalog
```

If `amark` is not installed, tell the user how to install it and continue only
after the markup is checked by hand.

## Phase 4: Generate the C4 document

Generate the document:

```bash
amark c4 . -o docs/architecture/architecture-markup-c4.md
```

Use the docs folder from Phase 2, for example `Docs/architecture/`.

The generator emits a System Context diagram and one Container diagram per
system, with each system's `contains` members inside a `System_Boundary`.
Undefined link targets render as external nodes. Element descriptions come from
`amark-text`. The file contains `amark-generated-by`, and the next run overwrites
it. Improve the metadata and regenerate instead of editing the output.

If `amark` is not runnable, write Mermaid C4 by hand using the mapping in the C4 profile:
`https://raw.githubusercontent.com/architecture-markup/amark/main/docs/profiles/c4.md`.

## Many repositories

Run from a directory whose subdirectories are the cloned repositories. Commit
nothing. Each team reviews its own repository.

1. If `amark` is missing, tell the user how to install it
   (`pip install git+https://github.com/architecture-markup/amark`) and wait.
2. Skim every repository, then create `architecture-catalog/` from the catalog
   template (`templates/architecture-catalog/` in the AMARK repository). Add one
   row per system to `systems.md` and one stub per external service to
   `externals/`. Remove the template's examples that nothing uses. Add an
   `.amarkignore` at the root that excludes each repository's fixtures and
   samples (for example `*/samples/`).
3. If a repository has one AMARK file per artifact, ask the user once which
   style to use (Phase 2) and pass the answer to every subagent. For each
   repository, start a new subagent that runs Phases 1-3 there. It reads
   `architecture-catalog/` first, follows its `amark-rules.md`, uses its ids
   and lists uncertain links in `docs/architecture/REVIEW.md`. It does not
   write to the catalog. It replies with any `EXT-` id it needed but did not
   find, and you add that stub to the catalog. Record each finished repository in
   `progress.md` so an interrupted run can resume.
4. Run `amark validate .` from the root and fix every error. Links to a shared
   resource that no repository in the run creates stay as warnings. List them
   in the summary. Then run
   `amark c4 . -o architecture-catalog/docs/architecture/architecture-markup-c4.md`.
5. Summarize: systems and artifacts found, the review items per repository, and
   artifacts with no `amark-owner`.

## Finish

Summarize for the user: which artifacts you tagged, which external and shared ids
you reused and which you proposed, what you added to the catalog, the validation result, and
the path to the generated C4 document. Flag any dependency you were unsure about
so a human can confirm it.

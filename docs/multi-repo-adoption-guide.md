---
amark-id: DOC-MULTIREPO-GUIDE
amark-kind: document
amark-links:
  - documents:DOC-AM-SPEC
---

# Marking up many repositories: a practical guide

This guide covers adopting Architecture Markup (AMARK) across tens or hundreds of
repositories, and declaring dependencies across repositories: your own REST APIs in other
repos, databases, external SaaS systems (Microsoft Intune, ServiceNow), and shared Key Vaults.

It assumes you know the core model from the [primer](architecture-markup-primer.md):
every artifact has an `id`, a `kind`, and a set of `links`. Flags, output files,
and exit codes are in the [CLI guide](cli-guide.md).

---

## Cross-repo links use global ids

**Links point at global ids, not at file paths.**

A link is `relation:TARGET-ID`. Nothing in the model names a repo, a branch, or a
path, so a component in one repository depends on an API in another repository by
naming its id:

- The producer declares `exposes:API-ORDERS`.
- Every consumer, in any repo, declares `consumes:API-ORDERS`.
- When the scanned indexes are combined, the graph connects automatically.

So:

1. **Ids must be globally unique** across every repository.
2. **External systems** (things with no repo of their own) still need a single,
   canonical place where their id is defined.

---

## Step 1: Adopt a naming convention for ids

Use the kind prefixes and the system-code rule from the
[primer](architecture-markup-primer.md#id-prefixes-and-kinds): a member of
`SYS-PEX` is `BE-PEX-ORDERS`, not a bare `BE-ORDERS`. Keep the system code short
(the same code as in `SYS-<CODE>`) and **reserve ids centrally** (see Step 3).

Ids must stay stable: every repo that links to an id breaks when it is renamed.
If an artifact moves to another system, keep its id. If you must rename, mark
the old id `deprecated` and create a new one. Diagrams flag the deprecated
artifact.

Shared libraries and internal packages (your own NuGet/npm/PyPI packages) are
`LIB-` artifacts defined in the library's own repo. Consumers link to them with
`depends_on:LIB-...`. Third-party packages from public registries are technical
dependencies meant to be discovered automatically, so do not mark them up. Make a
third party an `EXT-` artifact only when it must appear in the architecture.

---

## Step 2: Know where links can live

Markdown, YAML, and JSON files can carry `links`. Source code carries only an
identity marker (`// amark:id=BE-ORDERS`) and **cannot carry `links`** (see
[where metadata lives](architecture-markup-primer.md#where-metadata-lives)). So
the dependencies of a component live in a Markdown file, for example
`docs/architecture/architecture-markup.md`, which lists every artifact of the
repository under `amark-artifacts`.

### Code and IaC together: where does the tag go?

When a component exists both as source code and as infrastructure-as-code, they
are **two representations of the same artifact**: same id everywhere, and exactly
one file declares the `kind`.

| File | Carries | Role |
| ---- | ------- | ---- |
| The component's definition (`docs/architecture/architecture-markup.md`) | `amark-kind`, `amark-text`, `amark-owner`, `amark-lifecycle`, the links | **The definition**: the one file that owns the truth |
| The code entry point | `// amark:id=BE-ORDERS` | Identity: anchors the id in the implementation |
| The IaC that deploys it | `// amark:id=BE-ORDERS` (Bicep/Terraform comment) or top-level `amark-id:` (Kubernetes YAML, ARM/CloudFormation JSON) | Identity: anchors the same id in the deployment |

The scanner merges all three into one artifact (spec Section 8.3), so one node
connects intent (`.md`), implementation (code), and deployment (IaC).

Rules of thumb:

1. **Never a second `amark-kind` for the same id.** Two definitions are an id collision,
   which `amark validate` reports. IaC files carry `amark-id` only when
   a Markdown definition exists.
2. **Don't create one id per representation** (`BE-ORDERS` plus `DEP-ORDERS` splits
   the node in two). Exception: a CI/CD pipeline is its own artifact
   (`kind: pipeline`).
3. **A file carries at most one artifact**, unless it lists several under
   `amark-artifacts`. In a monolithic `main.bicep` the first marker wins, so tag it
   with the service's id, or better, split the IaC into one module per resource
   so each file can carry its own id.
4. **Resources that exist only in IaC** (a provisioned database, a queue):
   Kubernetes/ARM/CloudFormation files can carry the full definition
   (`amark-id` + `amark-kind`) directly. Bicep and Terraform (comment marker =
   identity only) need the definition in a `.md`. Either way, pick the file
   people edit when the resource changes.
5. **Co-locate a link with the file that embodies it** when a different team owns
   that truth, e.g. `reads_secrets_from:` in the deployment manifest next to
   the Key Vault reference. Merging unions links, so this composes with the
   `.md` definition. Default remains: links live in the definition.

**Worked example: an Azure App Service app with Bicep.** The repo has
`README.md`, `src/Orders.Api/Program.cs`, `infra/app.bicep`, `infra/sql.bicep`:

`README.md` (the definition):

```markdown
---
amark-id: BE-ORDERS
amark-kind: backend
amark-text: Orders API (Azure App Service).
amark-owner: team-commerce
amark-links:
  - exposes:API-ORDERS
  - persists_to:DB-ORDERS
  - reads_secrets_from:KV-COMMERCE-PROD
  - azure.hosted_on:ASP-COMMERCE
---
```

`src/Orders.Api/Program.cs` and `infra/app.bicep` (identity, same id):

```csharp
// amark:id=BE-ORDERS
```

```bicep
// amark:id=BE-ORDERS
resource app 'Microsoft.Web/sites@2023-12-01' = {
  ...
  // ConnectionStrings__Orders = '@Microsoft.KeyVault(SecretUri=...)'
  // ^ the secret-hidden edge - which is why persists_to:DB-ORDERS is
  //   declared in the README, where no scanner could ever find it
}
```

`infra/sql.bicep` gets the database's id (`// amark:id=DB-ORDERS`), and the
database's definition lives in `docs/architecture/architecture-markup.md`
(`amark-kind: database`) since Bicep cannot carry a `kind`. The shared
`KV-COMMERCE-PROD` and `ASP-COMMERCE` are defined in the platform repo whose IaC
creates them. This repo only references them, so `amark validate` reports *expected* dangling-link
warnings that resolve against the merged corpus.

An API you produce gets its own `API-` artifact in the same repo.

---

## Step 3: Create a central catalog repository

A small **catalog repository** (for example `architecture-catalog`) holds what no
system owns:

- `systems.md`: one row per system with its short code, repository and owner.
  The code goes into every id of the system (`BE-COMMERCE-ORDERS`).
- `externals/`: one stub per external service, such as ServiceNow or Intune.
- `amark-rules.md`: the rules every repository follows. The `introduce-amark` skill reads
  this file first, and its rules override the skill's own.

```markdown
---
amark-id: EXT-SERVICENOW
amark-kind: external
amark-text: Company-wide ServiceNow ITSM instance
amark-owner: platform-team
---

# ServiceNow
```

Everything a system owns, including its `SYS-` artifact, is defined in its own
repository. A shared Key Vault, database or queue is defined in the repository
whose IaC creates it. Every other repository only links to these ids.

---

## Step 4: Use a small, controlled relationship vocabulary

Pick the [relationships](architecture-markup-primer.md#relationships) you need,
for example `exposes`, `consumes`, `persists_to`, `reads_secrets_from`, and
`integrates_with`, and then freeze the list. `amark validate` warns on a name
that is neither registered nor namespaced (an error under `--strict`). Which
registered names you use is your choice.

---

## Step 5: Build the cross-repo graph

`amark scan` walks a **single** directory tree. For a cross-repo view, either scan
a parent folder that contains every repo (simplest), or scan each repo to a JSON
index and `amark merge` the indexes (scales to CI).

### Option A: Scan a parent folder

Check out all repositories under one parent directory and scan the parent:

```
workspace/
  architecture-catalog/
  commerce-orders/
  commerce-customers/
  ...
```

```bash
amark scan ./workspace
amark validate ./workspace
amark graph ./workspace
```

One scan of the parent folder finds every artifact and resolves the links between repos.

Only `workspace/.amarkignore` applies, not the `.amarkignore` files inside the repos. List the
paths to exclude in `workspace/.amarkignore`, for example `*/samples/`.

### Option B: Per-repo scan + merge

Each repo scans itself in its own CI and emits an index, and an aggregation step
merges the indexes into one graph.

```bash
# in each repo's CI, without --strict (see below)
amark validate .
amark scan . --format json > index.json

# in an aggregation step that collects every repo's index.json
amark merge repo-a/index.json repo-b/index.json ... --strict --format c4
```

**Excluding files.** List marked-up files that are not part of the repo's architecture
(generated examples, test fixtures, vendored code, format demos) in an `.amarkignore` at the
repo root (spec Section 8.1.1). Listed files stay out of the index and the merged graph:

```
# .amarkignore
samples/
vendor/
*.fixture.md
```

**Where `--strict` belongs.** Use it in the aggregation step, not in each repo. Within one
repo, a link to an artifact in another repo is a dangling reference (spec Section 8.5), so
`--strict` would fail every repo with cross-repo links. In the merged index, which holds every
artifact, a dangling reference is a real defect.

See [Validate across repositories](cli-guide.md#validate-across-repositories) for merge output and exit codes.

**Querying all repos.** `amark impact` and `amark tech` read index files as well as
directories. Point them at the merged index:

```bash
amark merge repo-*/index.json                              # -> docs/architecture-markup/index.json
amark impact API-ORDERS docs/architecture-markup/index.json
amark tech docs/architecture-markup/index.json
```

`amark impact API-ORDERS repo-orders/` answers only for that one repository, and
the answer looks complete. It misses every caller of the API in other repos.

---

## Keeping the metadata true

1. **Keep the surface minimal.** Record only what a machine cannot infer. Fewer
   hand-written links means less to rot. Technical dependencies are for automated
   discovery.
2. **Gate structurally in CI.** `amark merge --strict` over the merged
   corpus catches dangling targets, id collisions, and renamed artifacts on every
   commit. A renamed id breaks the aggregation build.
3. **Anchor ids in the code.** The `amark:id=...` marker in an entry-point source
   file shows up in code review, and deleting or renaming the component makes the
   mismatch visible.
4. **Regenerate, don't hand-edit, the diagrams.** Commit `amark c4` output in CI.
   Generation is deterministic, so the C4 document changes in git only when the
   metadata changes. An unexpected diagram diff in a PR shows drift.
5. **Make links part of the definition of done.** One review-checklist line:
   "if this PR adds or removes an integration, the component's `.md` says so."
   `amark impact <ID>` shows reviewers the blast radius of the artifact they are
   changing.
6. **Retire with `lifecycle`, not deletion.** Marking an artifact
   `deprecated`/`retired` keeps history, and diagrams flag it. Deleting it
   creates dangling links that `--strict` catches.

These checks do **not** catch a link that resolves but is stale, for example to an API the
component no longer calls. Planned automatic discovery from build files covers technical
dependencies. Integration edges hidden in secrets (`persists_to:...`, `integrates_with:...`)
stay hand-declared (see
[cloud inventories](architecture-markup-positioning.md#cloud-inventories)). Diagram diffs
(point 4) and the review checklist (point 5) keep these edges up to date.

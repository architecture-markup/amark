---
amark-id: DOC-AM-POSITIONING
amark-kind: document
amark-links:
  - documents:DOC-AM-SPEC
---

# How Architecture Markup relates to Backstage, CALM, EA tools, and C4 tooling

> **AMARK is a metadata format, not a product.** It lives *on* your files, needs no
> server, and feeds the tools you already run: it imports Backstage catalogs and
> exports ArchiMate, C4, and Backstage. Adopting AMARK does not replace anything.

| | **Architecture Markup** | **Backstage catalog** | **EA tools** (Archi, LeanIX, Ardoq, ...) | **Structurizr / C4 DSL** |
|---|---|---|---|---|
| What it is | An open metadata format + reference CLI | A developer-portal product | Enterprise architecture repositories | Model-as-code for C4 diagrams |
| Where the model lives | On each artifact's own files, in every repo | `catalog-info.yaml`, one file per repo, aggregated by a portal | A central database, maintained by architects | A dedicated model file (DSL), usually one per system |
| Runtime needed | Only a CLI in CI | A Backstage instance (Node app, database, plugins) | A server or SaaS licence | Structurizr service or CLI |
| Who maintains the data | The team, next to the code it describes, CI-gated | The team, in one portal-specific file | Architects, away from the code | Whoever owns the model file |
| Primary consumer | Any tool (JSON index, graph, C4, ArchiMate, Backstage) | The Backstage portal and its plugins | EA analysis, roadmaps, governance | Diagram rendering |
| Spec status | Open spec (this project), MIT | De-facto format tied to the product | Vendor metamodels. ArchiMate is the exchange standard | Vendor DSL |

## Backstage (and Port, Cortex, OpsLevel)

**What is the same:** both attach ownership, lifecycle, and dependency
metadata to repositories, both validate it, and both build a catalog/graph from it.
AMARK's `owner` and `lifecycle` fields are Backstage-compatible
(`production` is accepted as an alias of `active`).

**What is different:**

- **Metadata on the artifact, not about the repo.** Backstage describes each repo
  in one portal file. AMARK annotates the artifacts themselves (the ADR, the API's
  Markdown page, the Kubernetes manifest, the entry-point source file), so
  documents and code participate in the graph directly (`documents:`,
  `implements:`, identity markers in source).
- **Architecture breadth.** Backstage's kinds are service-catalog shaped
  (Component/API/Resource/System/Domain). AMARK's registry and profiles also cover
  business architecture (capabilities, events, requirements, decisions, TOGAF and
  ArchiMate vocabularies) and export to EA tooling. A catalog is one projection of
  the model, not the model.

**Coexistence and migration:**

```bash
# Already have Backstage? Import the catalog as AMARK artifacts:
amark import --format backstage ./repos -o index.json

# Adopted AMARK? Feed your portal from it:
amark export . --format backstage -o catalog-info.yaml
```

Mappings are in the [Backstage profile](profiles/backstage.md). One rollout: keep
Backstage as the portal and generate its catalog from AMARK in CI.

## EA tools: Archi, LeanIX, Ardoq, Bizzdesign

These are not competitors. They are **consumers**. Central EA models drift because
they are maintained away from the code. AMARK's role is to be the code-anchored
feed:

```bash
amark export .                       # ArchiMate Model Exchange File
```

Artifacts become ArchiMate elements and links become ArchiMate relationships (see
the [ArchiMate profile](profiles/archimate.md)), and the file imports into Archi and
most EA suites. Roadmaps, principles, plateaus, target architectures, and ADM
process work stay in the EA tool. AMARK supplies the *current-state application and
technology layers* that are otherwise the most expensive to keep true.

## Structurizr and the C4 DSL

Structurizr models are code, unlike hand-drawn diagrams, but the model lives in its
own file, separate from the artifacts it describes. AMARK inverts this: the
metadata sits on the files themselves, and C4 is a *projection* (`amark c4` renders a System Context diagram
plus one Container diagram per system, in Mermaid, viewable on GitHub/GitLab).
Structurizr's Java/.NET annotations are the closest precedent but are bound to one
language and toolchain.

Limits: Mermaid's C4 layout degrades on very large graphs (the per-system
container diagrams keep each diagram bounded), and AMARK does not model
deployment/environment topology (C4 level 4 and deployment diagrams are out of
scope by design).

## FINOS CALM (Common Architecture Language Model)

CALM (FINOS) is an open architecture-as-code spec with its own CLI and registry.
The differences:

- **Where the model lives.** CALM defines architecture in **dedicated
  machine-readable model documents** written against a JSON Meta Schema
  (separate model files). AMARK attaches metadata **onto the existing files** (front
  matter, YAML/JSON keys, source-comment markers), so the description sits next
  to the thing it describes and there is no parallel model tree to keep in sync.
- **Weight.** CALM is a rich metamodel (nodes, relationships, interfaces,
  controls, flows, patterns) aimed at formal architecture governance. AMARK is
  three keys you can add to a README in a minute.

## CODEOWNERS, ADRs, docs-as-code

Fully complementary. CODEOWNERS maps *files* to owners for review routing. AMARK's
`owner` names the accountable team for an *architectural artifact*, which may span
files and repos. ADRs are already Markdown. Giving them front matter
(`amark-kind: decision`) puts decisions into the same graph as the components they
affect, which a plain `docs/adr/` folder cannot do.

## Cloud inventories

Azure Resource Graph, AWS Config/AppRegistry, and GCP Asset Inventory/App Hub
know the **deployed instances in one cloud**. Each sees its own estate. None sees
intent (the logical architecture you meant to have), the other clouds, on-prem,
external SaaS dependencies, or the non-runtime artifacts an architecture is made
of (decisions, requirements, capabilities, documents).

Wiring hidden in secrets (connection strings in Key Vault or Secrets Manager) is
invisible to inventories, so AMARK is where it is declared.

AMARK is the layer above: the hand-stated, cross-environment model that the per-cloud
inventories instantiate. The [cloud profiles](profiles/) (`azure.*`, `aws.*`,
`gcp.*`) name the services. Comment markers carry ids in Bicep and YAML
templates, and the JSON binding (spec Section 6.5) covers comment-less formats like
CloudFormation and ARM JSON.

## AI coding agents

Coding agents (Copilot, Claude Code, Q Developer, Gemini Code Assist) read
repositories and need what AMARK records: what an artifact is, who owns it, what it
depends on, and what breaks if it changes. Prose conventions (`AGENTS.md`,
`CLAUDE.md`, `llms.txt`) explain *how to work here*. AMARK states *what exists and
how it connects*, and `amark validate` checks it in CI, where prose is not
checked. An agent that runs `amark scan --format json` or `amark impact BE-X` reads the
architecture instead of re-deriving it every session. An agent is also the
cheapest way to write the markup.

An agent (for example via the
[onboarding skill](../skills/introduce-amark/SKILL.md)) writes the markup, and
the `amark` CLI checks and projects it deterministically, offline and over every
file, so it can gate CI and merge indexes no single agent context could hold.

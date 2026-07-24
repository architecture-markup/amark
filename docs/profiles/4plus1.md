---
amark-id: DOC-4PLUS1-PROFILE
amark-kind: document
amark-links:
  - documents:DOC-AM-SPEC
---

# Architecture Markup: 4+1 View Model Profile

Maps Kruchten's 4+1 View Model onto AMARK. Like the [C4 profile](c4.md), this is a
**viewpoint mapping, not a metamodel**: the 4+1 views are projections of the AMARK
graph, so the core registry is enough and there are no `4plus1.*` kinds. 4+1 is
broader than any structural metadata layer, so the tables below also list what
AMARK does not cover.

## The five views

| View | Coverage | How AMARK serves it |
| ---- | -------- | ---------------- |
| Logical | Good | The core graph: `system`/`component`/`backend`/`frontend`/`api` with `exposes`/`consumes`/`implements`/`contains`. Render with `amark c4` or `amark graph`. |
| Development | Good | Metadata lives in the repos, identity markers in source, `library` for shared packages. The repository layout is the base of this view. |
| Process | Partial | The communication *topology*: `calls`/`called_by` (synchronous), `publishes_to`/`subscribes_to` (asynchronous), `reads_from`/`writes_to`. Runtime dynamics (instances, threads, replication, sequencing) are out of scope. |
| Physical (Deployment) | Weak, by design | AMARK does not model environments, nodes, or regions. Mitigations: the same id anchors the IaC files (see the adoption guide's code-and-IaC section), and cloud profiles add placement relationships (`azure.hosted_on`, `azure.deployed_to`). |
| Scenarios (+1) | Weak | `requirement` artifacts with `implements`/`implemented_by` give requirement traceability, but a scenario is an *ordered flow* across components. AMARK links are pairwise, unordered edges. Sequences are not expressible. |

## Per-view guidance

- **Logical view:** one `system` per bounded context, `contains:` for its
  members, `api` artifacts for the surfaces between them. `amark c4` renders
  the Context and Container projections, and `amark graph` gives the raw edges.
- **Development view:** tag entry points with `amark:id=` markers and define
  each component in a Markdown file next to its code. `LIB-` artifacts mark the
  shared internal packages worth showing. Third-party packages stay out (they
  are auto-discoverable technical dependencies).
- **Process view:** choose between `calls` (synchronous) and
  `publishes_to`/`subscribes_to` (asynchronous) with care. It is the most useful
  distinction in this view. `amark impact` answers "what is reached from here?".
  Describe concurrency and replication in prose next to the artifact
  (`amark-text` or the document body), not in links.
- **Physical view:** anchor deployment IaC with the artifact's id, use a cloud
  profile for placement edges, and keep environment topology (prod/staging,
  regions, scaling) in the IaC itself, where it is already machine-readable.
- **Scenarios:** model use cases as `requirement` artifacts. Components declare
  `implements:REQ-...`. The narrative walk-through of a scenario stays prose in
  the requirement's document body, where the graph links make it navigable.

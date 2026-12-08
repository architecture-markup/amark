---
amark-id: DOC-AM-PRIMER
amark-kind: document
amark-links:
  - documents:DOC-AM-SPEC
---

# Architecture Markup (AMARK): Primer

> **AMARK: make your repository self-describing.**

This **non-normative** introduction explains the idea and the common patterns of
Architecture Markup. The exact rules are in the
[Architecture Markup Specification](architecture-markup-spec.md). Where the
two disagree, the specification wins.

## What AMARK is

AMARK is **not** a documentation system and **not** a modelling language. It is a
lightweight metadata layer: Git-native, readable by humans and AI agents,
tool-independent, minimal, and adoptable one file at a time.

## The core idea

Every important artifact declares three things:

- **`id`**: a stable, unique identifier (case-insensitive, upper-case by
  convention), usually with a kind prefix such as `SYS-`, `API-`, `DB-`.
- **`kind`**: what the artifact is (`system`, `backend`, `api`, ...).
- **`links`**: typed relationships to other artifacts, written `relation:TARGET`.

```yaml
amark-links:
  - depends_on:DB-USERS
  - exposes:API-AUTH
  - implements:REQ-LOGIN
  - documents:ADR-OAUTH
```

The value spaces for `kind` and `relation` are open. The spec registers a core set
(Appendix A and B). Anything else is a namespaced name (`x-...` or a reverse-DNS
prefix such as `com.acme.saga`).

### Id prefixes and kinds

The prefix is a naming convention. The tool does not parse it, and `kind` is
authoritative.

| Prefix | `kind` | Example |
| --- | --- | --- |
| `SYS-` | `system` | `SYS-COMMERCE` |
| `BE-` | `backend` | `BE-ORDERS` |
| `FE-` | `frontend` | `FE-PORTAL` |
| `CMP-` | `component` (also a combined backend and frontend) | `CMP-AUTH` |
| `API-` | `api` | `API-ORDERS` |
| `DB-` | `database` | `DB-ORDERS` |
| `STG-` | `storage` (blob, file share, cache) | `STG-BLOBS` |
| `QUE-` | `queue` | `QUE-EVENTS` |
| `LIB-` | `library` | `LIB-CONTRACTS` |
| `EXT-` | `external` (third-party or SaaS, no repo of its own) | `EXT-SERVICENOW` |
| `KV-` | `resource` (shared infrastructure, such as a Key Vault) | `KV-SHARED-PROD` |
| `PER-` | `person` | `PER-CUSTOMER` |
| `DOC-` | `document` | `DOC-AM-SPEC` |
| `ADR-` | `decision` | `ADR-OAUTH` |
| `REQ-` | `requirement` | `REQ-LOGIN` |
| `CAP-` | `capability` | `CAP-BILLING` |
| `EVT-` | `event` | `EVT-ORDER-PLACED` |

The spec also registers `pipeline` and `test`. Ids are case-insensitive:
`BE-ORDERS` and `be-orders` are the same artifact, so two ids that differ only in
case collide.

In an estate with several systems, put the system code in each member's id:
`<PREFIX>-<SYSTEM>-<NAME>`. A member of `SYS-PEX` is `BE-PEX-ORDERS`, not
`BE-ORDERS`, which collides as soon as a second system has one. Embed the system
when the name after the prefix is a common noun (orders, auth, users, search).
Shared artifacts (`LIB-`, `EXT-`, `KV-`) carry no system segment. The segment
only prevents collisions. `contains:` links decide what belongs to a system.

### Relationships

The registered relationships are listed in
[spec Appendix B](architecture-markup-spec.md#appendix-b-registered-relationships-initial).
`depends_on:` is the generic fallback.

### Optional keys

- **`amark-text`**: a human-readable description. The reference `amark c4` uses
  it as the C4 element description.
- **`amark-owner`**: the accountable team or person (a slug or email).
- **`amark-lifecycle`**: `planned`, `experimental`, `active`, `deprecated`, or
  `retired`. Diagrams mark deprecated and retired artifacts.
- **`amark-technology`**: comma-separated technology tokens (`postgres-16`), for
  artifacts whose platform no build file states (databases, queues, storage, externals).
  Diagrams do not show it. `amark tech` builds a technology inventory from it to
  answer end-of-life questions.
- **Custom attributes**: any other `amark-` key, namespaced with your
  organization (`amark-acme-team`, `amark-acme-cost-center`). Un-prefixed names are
  reserved for the spec. AMARK ignores keys it does not recognise but
  **keeps** them, so you can extend AMARK or build plugins without changing the
  spec. They appear under `attributes` in `amark scan --format json`.

```yaml
amark-id: BE-ORDERS
amark-kind: backend
amark-text: Handles the order lifecycle
amark-owner: team-commerce
amark-lifecycle: active
amark-acme-team: commerce     # a custom attribute, kept for your tooling
```

## Where metadata lives

All AMARK keys use the `amark-` prefix so they never collide with the host file's
own keys (a blog's `id`, a Kubernetes `kind`, ...). A file holds at most one
artifact, unless it lists several (below).

- **Markdown** uses YAML front matter, including `amark-links`:

  ```markdown
  ---
  title: Authentication Service    # the document's own key, ignored by AMARK
  amark-id: CMP-AUTH
  amark-kind: component
  amark-links:
    - depends_on:DB-USERS
    - exposes:API-AUTH
  ---

  # Authentication Service
  ```

- **YAML and JSON** (Kubernetes, CloudFormation, ARM templates) hold top-level
  `amark-` keys next to the file's own:

  ```yaml
  kind: Deployment                 # Kubernetes' key, not AMARK's
  amark-id: DEP-BUILD
  amark-kind: pipeline
  ```

- **One Markdown file for several artifacts** lists them under
  `amark-artifacts`. A repository can keep all its artifacts in one
  `docs/architecture/architecture-markup.md`, with a short description below:

  ```markdown
  ---
  amark-artifacts:
    - amark-id: BE-SHOP-ORDERS
      amark-kind: backend
      amark-links:
        - exposes:API-SHOP-ORDERS

    - amark-id: API-SHOP-ORDERS
      amark-kind: api
  ---

  # Shop architecture
  ```

  A YAML file can also hold several artifacts, one per `---` document.

- **Source code** declares its id only, with a comment marker. Put the `links` in
  a Markdown file for the component.

  ```python
  # amark:id=CMP-AUTH
  ```

  ```csharp
  // amark:id=CMP-AUTH
  ```

Imports, packages, and other technical dependencies are meant to be discovered
automatically, so you do not write them by hand.

## Commands

`amark validate`, `graph`, `c4`, `impact`, `tech`, `merge`, `export` and
`import` work on the index (see the [CLI guide](cli-guide.md)). For many
repositories, see the [multi-repository adoption guide](multi-repo-adoption-guide.md).
For how AMARK compares with Backstage, EA tools, and C4 tooling, see the
[positioning document](architecture-markup-positioning.md).

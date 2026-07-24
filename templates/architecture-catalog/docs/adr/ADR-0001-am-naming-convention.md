---
amark-id: ADR-0001
amark-kind: decision
amark-links:
  - documents:EXT-SERVICENOW
  - documents:EXT-INTUNE
  - documents:KV-SHARED-PROD
---

# ADR-0001: Architecture Markup naming convention

## Status

Accepted.

## Context

We are adopting Architecture Markup (AMARK) across many repositories. AMARK links
resolve by **id**, not by path, so cross-repo dependencies only work if ids are
**globally unique** and if every repo uses the **same relationship words**. This
ADR fixes those rules so adoption stays consistent as it scales.

## Decision

### Id format

Every id is `PREFIX-NAME`, upper-case, using the kind and id prefix from the AMARK
primer (`docs/architecture-markup-primer.md` in the AMARK project). For a kind not
in the registry, use a namespaced kind (`x-...`) rather than inventing an
un-namespaced one.

**Members of a system embed the system's code in their id:**
`<PREFIX>-<SYSTEM>-<NAME>`. For `SYS-PEX`, write `BE-PEX-ORDERS` and
`API-PEX-ORDERS`, not the bare `BE-ORDERS`/`API-ORDERS`. A bare common noun
collides as soon as a second system has one. The system code is short and
matches the one in `SYS-<CODE>`.

Reserve each system code here before use. This table only reserves the code.
The `SYS-` artifact is defined in the system's own repo.

| Code | System | Owning repo |
| ---- | ------ | ----------- |
| `PEX` | (example) | (example) |

Boundaries: shared artifacts owned by no single system (`LIB-`, `EXT-`, `KV-`,
catalog entries) carry no system segment. The segment is a collision guard, not
a membership claim. `contains:` links are authoritative. If an artifact moves
between systems its id stays (rename only by deprecating the old id and minting
a new one).

Ids are **case-insensitive** and stored in canonical upper-case, and relationship
words are case-insensitive and canonical lower-case. Tools normalize both, so
`consumes:be-orders` resolves to `BE-ORDERS`. This also means ids that differ only
in case are the *same* id, and `amark merge` reports them as a collision.

### Ownership: one definition per id

An id is **defined** (given a `kind`) in exactly one place:

- Owned APIs, databases, components, systems -> defined in the **owning repo**.
- Owned shared libraries / internal packages (`LIB-`) -> defined in the
  **library's own repo** (the repo that builds and publishes it), never in this
  catalog.
- External systems and shared resources -> defined **once in this catalog**.

Consumers only **reference** ids in their `links`. They never redefine them.
`amark merge` reports any id defined in more than one index as a collision.

Third-party packages (public NuGet, npm, PyPI, ...) are technical dependencies that
should be discovered automatically from the build files. Do **not** create
artifacts for them. Represent an architecturally significant third party as an
`EXT-` artifact only when it genuinely needs to appear in the architecture.

### Where metadata lives

- Source code declares **identity only**: `# amark:id=BE-ORDERS`.
- Full `amark-id` + `amark-kind` + `amark-links` live in **Markdown front matter**
  (or YAML top-level keys). Do not author technical dependencies that build files
  or imports already state. They are out of scope for AMARK metadata.

### Custom attributes

Beyond `amark-id`/`amark-kind`/`amark-links`/`amark-text`, any `amark-<name>` key is
a custom attribute and is preserved by the tooling (it appears under `attributes`
in `amark scan --format json`). To keep our attributes from ever clashing with a field a
future AMARK spec version may define, **organization-specific attributes MUST be
namespaced with the `amark-example-` prefix**: e.g. `amark-example-team`,
`amark-example-cost-center`, `amark-example-jira`. Replace `example` with your
organization's short name. Un-prefixed custom names are reserved for
possible future standardization. Do not coin new un-prefixed attributes.

Register each `amark-example-` attribute here before use, with its meaning:

| Attribute                   | Meaning                   |
| --------------------------- | ------------------------- |
| `amark-example-team`        | Owning team (slug).       |
| `amark-example-cost-center` | Finance cost-center code. |
| `amark-example-jira`        | Jira project or epic key. |

Note: ownership, lifecycle, and technology do not need custom attributes.
`amark-owner`, `amark-lifecycle`, and `amark-technology` are registered core
fields (spec Sections 3.8-3.10). Use those.

### Relationship vocabulary

Use the registered relationships listed in the AMARK primer.

## Consequences

- Cross-repo graphs and C4 diagrams connect automatically once every repo follows
  these rules.
- A duplicated id fails the aggregation build (`amark merge` exits non-zero), so
  collisions are caught early.
- A relationship word outside the AMARK registry is namespaced (`x-...`, as for
  kinds) and added to this ADR before use, to keep graphs consistent.
- Custom attributes are namespaced (`amark-example-`) and registered here, so they never
  collide with future AMARK-registered fields.

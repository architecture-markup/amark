---
amark-id: DOC-BACKSTAGE-PROFILE
amark-kind: document
amark-links:
  - documents:DOC-AM-SPEC
---

# Architecture Markup: Backstage Interop

AMARK and the [Backstage](https://backstage.io) software catalog describe some of
the same things: components, APIs, systems, ownership, lifecycle. The reference CLI
converts the shared architecture fields both ways, so you can adopt AMARK and keep
an existing catalog. See [the positioning document](../architecture-markup-positioning.md)
for when to use which.

```bash
# Import an existing Backstage catalog as an AMARK index:
amark import --format backstage ./repos -o index.json

# Generate catalog-info entities from the AMARK graph:
amark export . --format backstage -o catalog-info.yaml
```

How `import` reads its input:

- It accepts files or directories. In a directory it looks for
  `catalog-info.yaml`/`.yml` files (the Backstage convention).
- It reads only YAML documents whose `apiVersion` starts with `backstage.io/`.
- It skips symlinks and version-control directories.
- Unreadable, oversized or malformed catalog files, invalid entity fields, and an
  input with no importable entities are errors (exit 2). On an error the existing output file
  is left unchanged.
- The output is a normal AMARK index, usable with `amark merge`.

The conversion covers architecture metadata only. It is not a lossless catalog
backup. Annotations, API definitions and other Backstage-specific fields are not
carried over.

## Entity mapping (import)

| Backstage entity | `amark-kind` |
| ---------------- | ------------ |
| `System` | `system` |
| `Component` (`spec.type: service`) | `backend` |
| `Component` (`spec.type: website`) | `frontend` |
| `Component` (`spec.type: library`) | `library` |
| `Component` (other types) | `component` |
| `API` | `api` |
| `Resource` (`spec.type: database`) | `database` |
| `Resource` (`spec.type: storage`) | `storage` |
| `Resource` (`spec.type: queue`/`topic`) | `queue` |
| `Resource` (other types) | `resource` |
| `Domain` | `backstage.domain` (namespaced) |
| `Group`, `User`, `Location`, `Template` | skipped (not architecture artifacts) |

Relations and fields:

- `dependsOn` -> `depends_on`, `providesApis` -> `exposes`, `consumesApis` -> `consumes`.
- `spec.system` and `spec.subcomponentOf` become `contains` links **on the
  parent**. If the parent entity is not in the input, it is created as a
  `system`/`component` artifact.
- `metadata.description` -> `amark-text`, `spec.owner` -> `amark-owner`,
  `spec.lifecycle` -> `amark-lifecycle`. `production` is a registered AMARK alias
  of `active`, so imported values validate.

Entity names become ids by replacing `.`/`_` with hyphens and upper-casing
(`orders-service` -> `ORDERS-SERVICE`).
Non-default namespaces prefix the id (`payments/orders` -> `PAYMENTS-ORDERS`).
References without a namespace resolve in the referring entity's namespace,
as described in [Backstage's entity references](https://backstage.io/docs/features/software-catalog/references/).
Two entities that map to one AMARK id are rejected, including different kinds
with the same name and names such as `orders.api` and `orders-api`. Rename these
before importing. AMARK ids are globally unique across kinds.

## Entity mapping (export)

| `amark-kind` | Backstage entity (`spec.type`) |
| ------------ | ------------------------------ |
| `system` | `System` |
| `component`, `backend` | `Component` (`service`) |
| `frontend` | `Component` (`website`) |
| `library` | `Component` (`library`) |
| `pipeline` | `Component` (`pipeline`) |
| `api` | `API` |
| `database` / `storage` / `queue` | `Resource` (same type) |
| `resource` / `external` | `Resource` (`resource`/`external`) |
| `document`, `decision`, `test`, `requirement`, `capability`, `event`, `person` | skipped (no catalog entity, reported on stderr) |

Relations and fields:

- `exposes` -> `providesApis`, `consumes` -> `consumesApis`, other links ->
  `dependsOn` refs. Inverse `called_by` and `implemented_by` links reverse the
  dependency direction.
- A system's `contains` members get `spec.system`.
- Lifecycle `active` exports as `production`, and `planned` as `experimental`.
- Artifacts with no `owner` export with `spec.owner: unknown`, because Backstage
  requires the field.
- Backstage requires `spec.definition` on APIs. AMARK holds no API payloads, so
  the export writes a placeholder.

`amark merge --format backstage` produces the same output from a set of per-repo
indexes, so a whole estate can feed one portal from CI.

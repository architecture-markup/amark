# Architecture Catalog

The canonical home for **shared and external Architecture Markup artifacts**: the
things that have no repository of their own but are referenced by many of your
repositories: third-party SaaS (ServiceNow, Microsoft Intune), shared
infrastructure resources (Key Vaults), and any cross-cutting artifact whose id
must mean the same thing everywhere.

Copy this directory into a new repository (for example `architecture-catalog`) to
get started.

## What belongs here

- **External systems** (`amark-kind: external`, `EXT-` ids): SaaS and third
  parties with no repo, e.g. `EXT-SERVICENOW`, `EXT-INTUNE`.
- **Shared resources** (`amark-kind: resource`, `KV-` ids): shared infrastructure
  such as Key Vaults, e.g. `KV-SHARED-PROD`.
- **The naming decision**: the ADR that defines the id and relationship rules for
  every repo (`docs/adr/`).

## What does *not* belong here

APIs and databases that are **owned by a specific repository** stay in that repo
and carry their own `API-`/`DB-` artifact. Consumers reference them by id from
their own `links`. They are never redefined here. The catalog is only for
artifacts that would otherwise have nowhere to live.

## How other repositories use it

Every repo links to these ids without redefining them:

```yaml
amark-links:
  - integrates_with:EXT-SERVICENOW
  - reads_secrets_from:KV-SHARED-PROD
```

## Layout

```
externals/    # EXT-* - third-party / SaaS systems
resources/    # KV-*  - shared infrastructure resources
docs/adr/     # naming and convention decisions
```

## Validating

With `amark` installed locally:

```bash
amark validate .
```

Or with Docker, without installing Python:

```bash
make build     # build a small image with amark installed
make validate  # docker run ... amark validate .
```

Validation is also wired into CI: `.github/workflows/validate.yml` installs amark
and runs `amark validate .` on every push and pull request.

Validation checks ids, grammar and collisions, and warns on missing kinds,
dangling links and unregistered names. When you scan all
repos together (or `amark merge` their `scan --format json` indexes), `merge`
additionally reports any id defined in more than one place. This is how a
catalog id accidentally duplicated in a product repo gets caught.

See [docs/adr/ADR-0001-am-naming-convention.md](docs/adr/ADR-0001-am-naming-convention.md)
for the id and relationship rules, and the multi-repository adoption guide in the
Architecture Markup project (`docs/multi-repo-adoption-guide.md`) for the full
workflow.

# Architecture Catalog

The list of all systems and the external services they use. Copy this directory
into a new repository (for example `architecture-catalog`).

```
amark-rules.md                                # rules for all repositories
systems.md                                    # system codes: SHOP, CRM, ...
externals/                                    # EXT-: ServiceNow, Intune, ...
docs/architecture/architecture-markup-c4.md   # C4 diagrams of all systems
```

## Rules

`amark-rules.md` holds the rules every repository follows. Change them there.
The `introduce-amark` skill reads that file first, and its rules win over the
skill's own.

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

In CI, `.github/workflows/validate.yml` installs amark and runs `amark validate .` on every
push and pull request.

Validation checks ids, grammar and collisions, and warns on missing kinds,
dangling links and unregistered names. When you scan all repos together (or `amark merge`
their `scan --format json` indexes), `merge` also reports any id defined in more than one
place.

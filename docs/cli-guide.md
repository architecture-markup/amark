# Using the AMARK CLI

Run `amark --help` for all options. A command without a path scans the current
directory. `scan`, `validate`, `graph`, `c4`, `export`, and `init` take one directory.

```bash
amark scan . --format json                # index on stdout
amark validate --strict .                 # gate a complete corpus
amark graph .                             # sorted, unique relationship edges
amark c4 .                                # docs/architecture-markup/architecture-c4.md
amark export . --format archimate          # docs/architecture-markup/model.archimate
amark export . --format backstage          # docs/architecture-markup/catalog-info.yaml
amark import --format backstage catalog-info.yaml -o imported.json
amark impact DB-ORDERS imported.json --format json
amark tech imported.json --format json
```

`--format` selects the output. For `scan`, `tech` and `impact` it is `text`
(default) or `json`. For `merge` it is `json` (default), `graph`, `c4`, `archimate`
or `backstage`. For `export` it is `archimate` (default) or `backstage`. `import`
requires `backstage`.
Other commands reject it.

`c4`, `export`, `import`, and `merge` write documents. Use `-o PATH` for an exact
destination, `--out-dir DIR` to change the output directory, or `-o -` for stdout.
Files are replaced atomically after generation. A failed c4, export, merge or import does
not overwrite a previous document or emit a partial index. Scan diagnostics go
to stderr. `-q` hides them without suppressing validation errors. The format of
`scan --format json` is described by [`schema/scan-index.schema.json`](schema/scan-index.schema.json).

## Validate across repositories

Each repository can reference shared artifacts defined elsewhere. Validate each
locally without `--strict`, then run the strict gate over the complete set:

```bash
mkdir -p indexes
amark validate ../orders
amark scan ../orders --format json -q > indexes/orders.json
amark scan ../shared-catalog --format json -q > indexes/shared.json
amark merge indexes/orders.json indexes/shared.json --strict
amark impact DB-ORDERS docs/architecture-markup/index.json
```

`merge` writes a global index by default. Choose another output with
`--format json`, `graph`, `c4`, `archimate`, or `backstage`. It reports an id
defined in more than one index as a `COLLISION` on stderr and exits non-zero on a
collision or a corpus error. Diagnostics go to stderr, so `-o -` stays pipeable.

An identity marker in one repository and its definition in another are one
artifact. Two definitions in one index are a collision.

## Exit codes and data quality

| Code | Meaning |
| --- | --- |
| `0` | Command completed. Non-strict validation may have warnings. |
| `1` | Validation failed, or `impact` could not find the requested artifact. |
| `2` | Invalid command, unreadable input, malformed index/catalog, or output error. |

Missing ids, collisions, non-string ids/kinds, malformed links and invalid link
targets fail validation. An id with no `kind` in the scanned repository, unregistered
names, dangling links, and invalid optional attributes warn by default. `merge`
fails on an id with no `kind` in the merged corpus. `--strict` makes all these
warnings errors.

Use one `relation:TARGET` per list item, or a single-entry mapping with a string
target. `null` and an absent `amark-links` mean no links. `false`, `0`, `""`, and
`{}` are errors. A scalar YAML id such as `123` must be quoted to be a string.
Metadata is read as YAML 1.2, so `yes`, `no`, `on`, `off` and dates are strings.

Discovery skips files that do not satisfy an AMARK binding and reports likely
malformed metadata as diagnostics. Review these diagnostics: strict validation
cannot validate metadata that was not extracted. Symlinks, special files, VCS
storage, oversized files and `.amarkignore` exclusions do not enter the index.

Impact reports describe the declared relationship graph, including documentation
and containment links. They are a review aid, not a prediction that every listed
artifact will fail at runtime. Undefined dependents are labelled explicitly.

Backstage import converts shared architecture fields and preserves non-default
namespaces in ids. It rejects ambiguous name conversions instead of combining
entities. See the [interop profile](profiles/backstage.md) for mappings and limits.

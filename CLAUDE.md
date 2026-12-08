# CLAUDE.md

Guidance for Claude Code (claude.ai/code) in this repository.

## What this project is

Architecture Markup (AMARK) is a specification plus a reference CLI (`amark`). Files in a
Git repository carry a little metadata (`id`, `kind`, `links`), and humans and AI agents
reconstruct architecture, relationships and ownership from it without a separate model file.

The spec is the source of truth: `docs/architecture-markup-spec.md` (non-normative
companion: `docs/architecture-markup-primer.md`). `src/amark/` is the reference
implementation and must match the spec. When changing behavior, update the spec first,
then the code and examples.

## Commands

Docker first, no host Python needed: `make build`, `make scan`, `make validate`,
`make test`, `make clean`. `make verify` runs the local equivalent of CI.

Without Docker (Python 3.11+, only dependency PyYAML):

- `pip install .` then `python -m amark.cli <command> <path>`
- All tests: `python -m unittest discover -s tests -v`
- One test: `python -m unittest tests.test_cli.ArchitectureMarkupTests.test_scan_repository_reads_yaml_identity`

## CLI

`docs/cli-guide.md` defines exit codes, output flags, validation severities,
link forms, merge across repositories. Default command `scan`, default path `.`.

| Command | Function | Output |
| --- | --- | --- |
| `init` | `init_repository()`, never overwrites a file | files |
| `scan` | `scan_repository()`. `--format json` includes `attributes` | stdout |
| `validate` | `validate_artifacts()` + warning finders, `--strict` | stdout |
| `graph` | `build_graph()` | stdout |
| `c4` | `build_c4()` | document |
| `tech` | `build_tech_inventory()`, `--format json` | stdout |
| `impact <ID> [sources...]` | `build_impact()`: dependencies plus transitive dependents (reverse-link BFS), `--format json`, exit 1 if the id is undefined | stdout |
| `merge` | `merge_indexes()`, `--format json\|graph\|c4\|archimate\|backstage` | document |
| `export` | `build_archimate()` (default) or `--format backstage` (`backstage_entities()`) | document |
| `import` | `--format backstage` only: `collect_backstage_documents()`, `artifacts_from_backstage()`. Mappings in `docs/profiles/backstage.md` | document |

Rules:

- Documents go to `DEFAULT_OUTPUT_DIR` (`docs/architecture-markup/`, relative to the
  working directory) with a name from `DEFAULT_OUTPUT_NAMES`, via `resolve_output()`.
  Reports (`scan`, `graph`, `validate`, `impact`, `tech`) print to stdout, not to that directory.
- `SINGLE_ROOT_COMMANDS` (`scan`, `validate`, `graph`, `c4`, `export`, `init`) take
  exactly one directory. A file or a second path exits with 2 and never reports on the first path.
- `impact` and `tech` accept directories and index files, mixed (`collect_artifacts()`).
  Dependents usually live in other repos, so one repo gives an incomplete answer. Pass
  the index from `merge`. A malformed index is exit 2, never an empty result. An id with no
  `kind` warns (stderr), as in `validate`.
- Only `merge` sees a complete corpus, so only it detects cross-repo dangling
  references (spec 8.4/8.5).
- `tech` output is never rendered in diagrams (spec Section 3.10).
- ArchiMate mapping: `ARCHIMATE_ELEMENT_TYPES`, `ARCHIMATE_REL_TYPES`. Data stores and
  queues are `SystemSoftware`. An Access link to a non-passive element
  (`ARCHIMATE_PASSIVE_TYPES`) is exported as Serving. XML is escaped with stdlib
  `xml.sax.saxutils.escape`.
- Scan diagnostics go to stderr by default (`scan_repository(root, diagnostics=[...])`).
  `-q` suppresses them. `--verbose` is accepted and has no effect.

## Architecture

The code is in two files.

### `src/amark/__init__.py`: core library

`scan_repository()` extracts one artifact (`id`, `kind`, `links`, `source`, `attributes`)
per file with metadata, or one per `amark-artifacts` entry (Markdown) or per
document of a YAML stream (`source` is then `path#N`):

| Extension | Parser |
| --- | --- |
| `.md`, `.markdown` | `parse_markdown_front_matter()`, then `amark_fields()` or `parse_artifact_list()` |
| `.yml`, `.yaml` | `parse_yaml_artifacts()`, falls back to the `amark:id=` marker |
| `.json` | `parse_json_identity()` (spec Section 6.5, no marker) |
| other | `parse_source_identity(text, suffix)` via `AMARK_ID_PATTERN`. Identity only, `kind` empty |

Fields:

- Keys use the `amark-` prefix so they never collide with a host file's
  `id`/`kind`/`links`. Only files with `amark-id`/`amark-kind` or the marker are artifacts.
- `amark_fields()` keeps every other `amark-*` key (prefix stripped) in `attributes`
  (spec Section 3.6).
- `amark-text` is the C4 description (`_c4_desc`).
- `amark-owner`, `amark-lifecycle`, `amark-technology`, `amark-generated-by` are registered
  (spec 3.8-3.11). `find_attribute_warnings()` warns on non-strings and lifecycles outside
  `REGISTERED_LIFECYCLES` (`production` aliases `active`). The C4 index shows
  owner/lifecycle, and `_c4_desc` marks `deprecated`/`retired`.

Discovery:

- Artifacts with `amark-generated-by` are excluded (`include_generated=False`, CLI
  `--include-generated`). `build_c4()` writes that key and `documents:` links into its
  output. Without the exclusion, each generated document would change the next scan's count.
- `os.walk(followlinks=False)`: symlinks and special files are skipped (spec Section 10).
- `VCS_DIRS` (`.git`, `.hg`, `.svn`, `_darcs`) are pruned (spec Section 8.1).
- `.amarkignore` at the scan root applies (`load_ignore_patterns()`, `is_ignored()`, spec
  8.1.1). This repo's `.amarkignore` excludes `samples/` and `templates/`, but
  `amark scan samples/` still scans them.
- The marker counts only inside a host-language comment (`COMMENT_SYNTAX`, spec 6.4).
  A comment marker inside a quoted string does not start a comment. Of the quotes, only
  triple quotes and backticks span lines (spec 6.4). Otherwise docs, fixtures and diagnostic strings would declare ids.
- Valid ids, kinds and links are canonicalized and duplicate links dropped. Malformed
  values stay for validation.
- YAML is read by the YAML 1.2 core schema (`_SafeNoAliasLoader`), not PyYAML's 1.1:
  `no`/`on` and dates are strings. JSON output goes through `to_json()` (RFC 8259).

Validation:

- `validate_artifacts()` errors: missing `id`, bad grammar (`ID_GRAMMAR`), intra-repo
  collisions, and an id with no `kind` when `require_definitions` is true (`merge`).
  `validate`, `c4`, `export`, `impact` and `tech` pass `require_definitions=False` and
  warn through `find_undefined_ids()`.
- `find_dangling_links()` and `find_name_warnings()` warn (names outside
  `REGISTERED_KINDS`/`REGISTERED_RELATIONSHIPS` and not `is_namespaced_name`).
  `--strict` makes warnings errors.
- `iter_links()` is the canonical link parser, and `cli.py` imports it. It accepts only the
  two spec forms. List-valued or multi-entry mappings are validation errors.
- `normalize_id()`/`normalize_name()` fold ASCII case (ids upper, names lower), so dedup
  and collision checks are case-insensitive.

### `src/amark/cli.py`: argparse entry point

- `merge_artifacts_by_id()` collapses a marker and a Markdown file sharing an id: first
  non-empty `kind`, union of `links`.
- `build_c4()` writes one System Context diagram in total and one Container diagram per
  system.
  The System Context diagram shows systems and the person, external and resource nodes
  linked to or from a system. A link of a system's member is drawn on that system.
  A Container diagram puts the system's `contains` members in a `System_Boundary`
  (`_system_container_diagram()`). Uncontained containers go to "Unassigned",
  out-of-system targets render as `_Ext`, and undefined targets become external
  placeholders.
- `C4_KINDS` is the single kind -> C4 table. Kinds in neither it nor `C4_SKIP` render as
  `Container`, so new kinds need no code change.
- `merge_indexes()` collapses each index locally first, validates candidates with
  index-qualified paths, then flags ids defined in more than one index. A marker in one
  repo plus a definition in another is not a collision.
- Impact and Backstage export account for inverse relationships. Backstage import rejects
  malformed files/entities and id collisions, and prefixes non-default namespaces.
- Output order is stable across input permutations.

### Links

`links` has two forms, both in samples and tests: a string (`depends_on:DB-USERS`) and a
single-entry mapping. Code that touches links must handle both.

## Conventions

- Also follow `AGENTS.md`.
- When the metadata model or CLI changes (fields, kinds, relationships, id conventions,
  commands), update every agent surface in the same pass: spec, then primer,
  agent-instructions, cheatsheet, the skill (`skills/introduce-amark/SKILL.md`), CLAUDE.md
  and README command lists, guide and catalog-template examples. Grep `*.md` for the new
  key or command.
- `samples/` is generated by `scripts/generate_samples.py`. Regenerate, do not hand-edit
  in bulk.
- Dependencies: minimize them, and document why any new dependency is safe.
- Versions:
  - Pin exactly, with the SHA-256 of every release file, installed with
    `--require-hashes`: `requirements-pinned.txt` (runtime, CI/Docker),
    `requirements-dist.txt` (build + setuptools, builds use `--no-isolation`),
    `requirements-build.txt` (PyInstaller, Python 3.10+), `requirements-audit.txt`
    (CI `pip-audit`). Plus commit-SHA-pinned GitHub Actions, digest-pinned base images.
  - Releases: `make release TAG=vX.Y.Z` only checks metadata, tags and pushes. CI builds
    and uploads everything after approval in the `release` environment (`v*` tags only).
  - Never adopt a version released less than 7 days ago. When bumping, check the PyPI
    release date and update the date comment.
  - `pyproject.toml` keeps compatible floors (`PyYAML>=6.0`) for library consumers. Pins
    live in the requirements files.

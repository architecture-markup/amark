---
amark-id: DOC-AM-SPEC
amark-kind: document
amark-links:
---

# Architecture Markup (AMARK) Specification

- **Version:** 1.55
- **Status:** Stable
- **Date:** 2026-12-06
- **Editors:** Wolfberry AB
- **This document is normative.** A companion, non-normative introduction is the
  [Architecture Markup Primer](architecture-markup-primer.md).

## Abstract

Architecture Markup (AMARK) is a minimal, open format for attaching architectural
metadata to the files of a source repository. Each important artifact declares an
identifier, a classification, and a set of typed relationships to other artifacts.
This document specifies the AMARK data model, its concrete syntax and host-format
bindings, the rules for comparing and canonicalizing identifiers, the processing
model a conforming implementation follows, and the extensibility and registry
mechanism for classification and relationship names.

## Status of this document

This is version 1.55 of the Architecture Markup specification. It is stable: a
change that would make existing conforming markup invalid or change its meaning
requires a new major version. Files do not state which version of this
specification they follow. A consumer applies the version it implements.

---

## 1. Introduction

AMARK attaches an id, a kind and typed links to selected files of a corpus.
Consumers build an index and a directed graph from them (terms in Section 2.2).

AMARK specifies only what a human must state and a machine cannot infer. Technical dependencies
derivable from build files or imports are out of scope for hand-authored metadata (see the Primer).

This document does not define any command-line interface, tool behavior beyond the
processing model, or project governance. Those are non-normative.

---

## 2. Conformance and terminology

### 2.1 Requirements notation

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD",
"SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be
interpreted as described in BCP 14 [RFC2119] [RFC8174] when, and only when, they
appear in all capitals, as shown here.

### 2.2 Terminology

- **Artifact**: a named unit of architecture declared by AMARK metadata in one file.
- **Id**: the identifier of an artifact (Section 4).
- **Kind**: a name classifying an artifact (Section 3.3).
- **Link**: a directed, typed relationship from one artifact to a target id.
- **Relationship**: the name (type) of a link (Section 3.5).
- **Definition**: an artifact declaration that provides a `kind`.
- **Identity declaration**: a declaration that provides an `id` but no `kind`
  (Sections 6.4, 8.3).
- **Corpus**: the files of one or more repositories that a consumer processes as
  one unit.
- **Complete corpus**: a corpus that contains the definition of every id its
  artifacts declare or reference. A consumer cannot detect completeness. The user
  asserts it, for example by merging the indexes of all repositories.
- **Index**: the set of artifacts a consumer derives from a corpus.
- **Producer**: software or a person that writes AMARK metadata.
- **Consumer**: software that reads AMARK metadata, for example a validator or a
  graph or diagram generator.
- **Dangling reference**: a link whose target id is not defined in the corpus.

### 2.3 Conformance targets

A **conforming document** is a single file whose AMARK metadata satisfies Sections 3
through 7.

A **conforming producer** MUST emit only conforming documents.

A **conforming consumer** MUST implement the processing model of Section 8, MUST
apply the canonicalization of Section 7 when comparing ids and names, and MUST
ignore metadata it does not understand rather than rejecting the artifact
(Section 3.6).

---

## 3. Data model

### 3.1 Artifact

An artifact has the members below. In host files each member's key has the reserved `amark-`
prefix, which keeps it apart from the host file's own keys (Section 6).

| Member  | Key on disk   | Requirement | Type                          |
| ------- | ------------- | ----------- | ----------------------------- |
| `id`    | `amark-id`    | REQUIRED    | string (an id, Section 4)     |
| `kind`  | `amark-kind`  | REQUIRED*   | string (a name, Section 3.3)  |
| `links` | `amark-links` | OPTIONAL    | list of links (Section 3.4)   |
| `text`  | `amark-text`  | OPTIONAL    | string (free text, Section 3.7) |
| `owner` | `amark-owner` | OPTIONAL    | string (free text, Section 3.8) |
| `lifecycle` | `amark-lifecycle` | OPTIONAL | string (Section 3.9)  |
| `technology` | `amark-technology` | OPTIONAL | string (token list, Section 3.10) |
| `generated-by` | `amark-generated-by` | OPTIONAL | string (Section 3.11) |

\* `kind` is REQUIRED for a **definition**. An **identity declaration**
(Section 6.4) provides `id`, omits `kind` and may provide `links`. It is a partial
artifact that a consumer merges with the definition of the same id (Section 8.3).

A file contains **at most one** artifact, except a Markdown file that lists its
artifacts under `amark-artifacts` (Section 6.2) and a YAML file, which contains at
most one artifact per YAML document (Section 6.3). A producer MUST NOT declare more
than one artifact in any other way.

### 3.2 `id`

The `id` member is REQUIRED and MUST be a non-empty string conforming to the id
grammar (Section 4). Within a corpus, an id MUST identify at most one artifact when
compared case-insensitively (Section 7). Two definitions that resolve to the same
canonical id are an **id collision** and MUST be reported as an error by a
conforming consumer that validates.

### 3.3 `kind`

The `kind` member classifies the artifact. It MUST be a non-empty **name**
(Section 5.3). Names are drawn from the kind registry (Appendix A) or are
namespaced private names (Section 9). A `kind` that is neither is a warning, or an
error under a strict mode (Section 8.6). A consumer MUST NOT reject an artifact solely
because its `kind` is unrecognized. Unrecognized kinds are treated as opaque.

### 3.4 `links`

The `links` member, if present, MUST be a list. An absent `amark-links` key, or a
key whose value is YAML null, is equivalent to an empty list. A value that is
present, non-null, and not a list is a validation error. Each element MUST be a
link in one of the two equivalent forms defined in Section 5.4. A link denotes a
directed relationship **from** the containing artifact **to** the target id.

Links are unordered. A consumer MUST treat duplicate links (same canonical
relationship and same canonical target, see Section 7) as a single link,
regardless of the form in which each was written. A link's target MUST be an id
(Section 5.2). A target that violates the grammar is a validation error
(Section 8.4). A valid target that resolves to no artifact is a dangling reference
(Section 8.5).

### 3.5 Relationships

The relationship name of a link MUST be a **name** (Section 5.3), drawn from the
relationship registry (Appendix B) or a namespaced private name (Section 9). A
consumer MUST NOT reject a link solely because its relationship is unrecognized.

### 3.6 Custom attributes (extensibility)

A producer MAY carry any number of **custom attributes** as additional `amark-`
prefixed keys (for example `amark-acme-team` or `amark-acme-cost-center`).
This is the extension point for plugins and for organization- or project-specific
metadata. No spec change is needed to add one.

A conforming consumer MUST NOT reject an artifact because of a custom attribute it does not
recognize. A consumer that emits an index or other machine-readable output SHOULD **preserve**
custom attributes, keyed by the attribute name with the `amark-` prefix removed.

Keys **without** the `amark-` prefix are outside AMARK's namespace entirely. They
belong to the host file (for example a static-site generator or Kubernetes) and a consumer
MUST ignore them. To avoid clashes, a custom attribute name SHOULD NOT reuse a name
this specification defines (`id`, `kind`, `links`, `text`, `owner`, `lifecycle`,
`technology`, `generated-by`). Future versions MAY define further attribute names,
so a producer SHOULD namespace organization- or vendor-specific attributes as
`amark-<vendor>-<name>` (for example `amark-acme-team`). Un-prefixed custom names
are reserved for future registration.

### 3.7 `text`

The `text` member (`amark-text`) is OPTIONAL and, if present, MUST be a string. It
is a human-readable, free-text description of the artifact, intended for people and
for rendering (for example as a C4 element description). It carries no structured
meaning and is not an id or a name. It is not subject to the grammars of Section 5
or the canonicalization of Section 7.

### 3.8 `owner`

The `owner` member (`amark-owner`) is OPTIONAL and, if present, MUST be a
non-empty string. It names the team or person accountable for the artifact: a
team slug, an email address, or any reference meaningful to the organization. It
is free text like `text` (Section 3.7): not an id, not subject to the grammars of
Section 5. Consumers SHOULD surface `owner` in generated indexes and documents.

### 3.9 `lifecycle`

The `lifecycle` member (`amark-lifecycle`) is OPTIONAL and, if present, MUST be a
string. It states where the artifact is in its life. The registered values are:

| Value          | Meaning                                             |
| -------------- | --------------------------------------------------- |
| `planned`      | Decided but not yet built.                          |
| `experimental` | Built, but not yet a commitment (pilot, spike).     |
| `active`       | In production use.                                  |
| `production`   | Alias of `active` (Backstage compatibility).        |
| `deprecated`   | Still running. Do not build new dependencies on it. |
| `retired`      | No longer running, kept for historical reference.   |

Lifecycle values are compared case-insensitively (canonical form lower-case,
Section 7). A consumer MUST accept an unregistered value as opaque, and a
validator SHOULD report it as a producer-conformance warning (like unregistered
names, Section 8.6). Consumers that render diagrams SHOULD mark `deprecated` and
`retired` artifacts visibly.

### 3.10 `technology`

The `technology` member (`amark-technology`) is OPTIONAL and, if present, MUST
be a string: a comma-separated list of short technology tokens, each optionally
carrying a version (`postgres-16` or `dotnet-8, ef-core`). For comparison and
aggregation, a consumer splits the value on `,`, trims whitespace, and
lower-cases each token (Section 7).

Technology belongs on artifacts whose platform is stated nowhere
machine-readable: databases, queues, storage, and external systems. For code
artifacts (backends, frontends, libraries), the technology is already derivable
from build files, so producers SHOULD prefer automated discovery over
hand-written values, which drift on upgrade.

Consumers that render architecture diagrams SHOULD NOT display `technology` by
default. The member exists for inventories and aggregation (for example an
end-of-life or consolidation report), not for diagrams.

### 3.11 `generated-by`

The `generated-by` member (`amark-generated-by`) is OPTIONAL and, if present,
MUST be a string naming the producer that wrote the file, for example
`amark c4`.

It marks an artifact whose declaration a tool wrote.

A producer that writes a marked-up file SHOULD set it. A file carrying it SHOULD
NOT be hand-edited: the next run overwrites it.

A consumer performing discovery (Section 8.1) SHOULD exclude artifacts carrying
`generated-by` from the index by default, and MAY offer a mode that includes
them.

The exclusion is a discovery rule, not a statement that the artifact is invalid.
A generated artifact still carries a well-formed `id`, `kind` and `links`, and a
consumer told to include them MUST treat them like any other.

---

## 4. Identifiers

An id is a sequence of alphanumeric segments joined by single hyphens. Ids are
US-ASCII only.

By convention (not a requirement), an id begins with an upper-case prefix denoting
its kind (for example `SYS-`, `CMP-`, `API-`, `DB-`, `STG-`, `EXT-`, `LIB-`). See
the Primer. The
prefix carries no normative meaning. The `kind` member is authoritative.

---

## 5. Syntax and grammar

This section uses ABNF [RFC5234]. Core rules `ALPHA`, `DIGIT`, and `WSP` are as
defined in [RFC5234] Appendix B. String literals prefixed `%i` are
case-insensitive and `%s` case-sensitive per [RFC7405].

### 5.1 Character set

All AMARK tokens (ids, names, relationships) are US-ASCII. The surrounding host file
MAY be any encoding permitted by its host format, but a conforming consumer MUST
support UTF-8 [RFC3629] and MAY decline to process files it cannot decode as UTF-8.

### 5.2 Id grammar

```abnf
id       = segment *( "-" segment )
segment  = 1*( ALPHA / DIGIT )
```

An id therefore MUST NOT begin or end with a hyphen and MUST NOT contain two
consecutive hyphens.

### 5.3 Name grammar (kinds and relationships)

```abnf
name        = registered-name / private-name
registered-name = lc-start *( lc / DIGIT / "_" )
private-name    = ( %s"x-" / rdns "." ) 1*( lc / DIGIT / "_" / "-" )
rdns        = label *( "." label )
label       = lc *( lc / DIGIT / "-" )
lc-start    = %x61-7A                ; a-z
lc          = %x61-7A                ; a-z
```

The grammar is applied to the **canonical (lower-cased) form** of the name
(Section 7). The `x-` prefix and `rdns` labels are therefore matched
case-insensitively (`X-Foo` canonicalizes to `x-foo`). Registered names occupy the
un-namespaced space and are assigned only through the registries (Section 9), and
by convention use `_` as their word separator (`depends_on`). The hyphen is
reserved for `x-` and reverse-DNS private names. Private names MUST be namespaced
(Section 9.3). Names are compared case-insensitively. The canonical form is
lower-case.

### 5.4 Link grammar

A link element is either a string or a single-entry mapping. Both forms are
normatively equivalent:

```abnf
link-string  = relation ":" target
relation     = name
target       = id
```

The mapping form is a YAML mapping with exactly one entry whose key is the
`relation` and whose value is the `target`:

```yaml
- depends_on: DB-USERS     # mapping form (a space after ':' makes it a YAML mapping)
- depends_on:DB-USERS      # string form (no space) - equivalent
```

Whitespace around the relationship and the target is trimmed (Section 7).

In the string form, the **first** colon separates the relationship from the target. A link string
with more than one colon therefore has a target that violates the id grammar (Section 5.2), which
is a validation error (Section 3.4). Producers SHOULD use the string form.

### 5.5 Identity-marker grammar

```abnf
marker    = %i"amark:id" ( eq / 1*WSP ) id
eq        = *WSP "=" *WSP
```

The `amark:id` keyword is matched case-insensitively. A marker MAY appear anywhere
within a host-language comment (Section 6.4). The id ends the marker only if the next
character is not a letter, digit, `_`, `.` or `-`. Otherwise there is no marker.
`amark:id=CMP-AUTH.v2` and `amark:id=CMP-AUTH.` therefore declare nothing.

---

## 6. Host-format bindings

A consumer determines a file's binding from its file-name extension. A consumer
MUST support the bindings below and MAY support additional ones.

| Extension(s)          | Binding             | Section |
| --------------------- | ------------------- | ------- |
| `.md`, `.markdown`    | Markdown front matter | 6.2   |
| `.yml`, `.yaml`       | YAML document       | 6.3     |
| `.json`               | JSON document       | 6.5     |
| any other             | Source identity marker | 6.4  |

### 6.1 General

A file provides AMARK metadata only if it satisfies its binding below. A file that does
not is treated as carrying no AMARK metadata and contributes no artifact. This is not
an error.

### 6.2 Markdown front matter

The metadata is a YAML [YAML] mapping in a front-matter block. The block MUST begin at the first
byte of the file, after an optional UTF-8 byte order mark, with a line containing exactly `---`,
and MUST be terminated by a subsequent line containing exactly `---`. The text
between the delimiters MUST be a YAML mapping. Its top-level `amark-id`,
`amark-kind`, and `amark-links` keys are interpreted as the artifact `id`, `kind`,
and `links` (Section 3). Other `amark-` keys are attributes (Sections 3.6-3.11).
Keys without the `amark-` prefix belong to the host document and are ignored.

If the block is absent, is not at the start of the file, is not terminated, does
not parse as a YAML mapping, or contains none of `amark-id`, `amark-kind` and
`amark-artifacts`, the file carries no AMARK metadata.

Instead of top-level `amark-id` and `amark-kind`, the block MAY carry
`amark-artifacts`, a list in which each entry is a mapping with the same `amark-`
keys as a block that declares one artifact. Each entry is one artifact, identified
by the source path followed by `#` and its position in the list, counted from 1
(for example `docs/architecture/architecture-markup.md#2`). An entry that is not a mapping or
has neither `amark-id` nor `amark-kind` is an artifact with no id, which is a
validation error (Section 8.6). A block that carries both `amark-artifacts` and a
top-level `amark-id` or `amark-kind` is a validation error. Two definitions of the
same id in one list are an id collision (Section 3.2). Blank lines between entries are allowed.

```markdown
---
amark-artifacts:
  - amark-id: BE-SHOP-API
    amark-kind: backend
    amark-links:
      - persists_to:DB-SHOP-ORDERS

  - amark-id: DB-SHOP-ORDERS
    amark-kind: database
---

# Shop architecture
```

```markdown
---
title: Authentication Service     # the host document's own key, ignored
amark-id: CMP-AUTH
amark-kind: component
amark-links:
  - depends_on:DB-USERS
  - exposes:API-AUTH
---
```

### 6.3 YAML document

The file is a YAML stream of one or more documents, separated by lines containing
`---`. Each document that is a mapping is read on its own. Its top-level
`amark-id`, `amark-kind`, and `amark-links` keys are interpreted per Section 3.
Other `amark-` keys are attributes (Sections 3.6-3.11). Top-level keys without the
`amark-` prefix belong to the host file (for example a Kubernetes manifest's
`kind:`) and are ignored. A document that is not a mapping, or which contains
neither `amark-id` nor `amark-kind`, contributes no artifact. A file that does not
parse as YAML, or none of whose documents contributes an artifact, carries no AMARK
metadata, but MAY still carry an identity-only comment marker (Section 6.4), which
is then used instead.

A file that declares more than one artifact identifies each by its source path
followed by `#` and the position of its document in the stream, counted from 1
(for example `deploy/orders.yaml#2`). Two definitions of the same id in one file are an id
collision (Section 3.2).

```yaml
apiVersion: apps/v1
kind: Deployment                  # Kubernetes' key, not AMARK's
metadata:
  name: orders
amark-id: DEP-ORDERS
amark-kind: pipeline
```

One file can describe several artifacts:

```yaml
amark-id: BE-SHOP-ORDERS
amark-kind: backend
amark-links:
  - exposes:API-SHOP-ORDERS
---
amark-id: API-SHOP-ORDERS
amark-kind: api
```

### 6.4 Source identity marker

A source file declares **identity only**: an `id`, with no `kind` and no `links`.
Identity is declared by a marker (Section 5.5) appearing inside a comment in the
host language, for example:

```csharp
// amark:id=CMP-AUTH
```

```python
# amark:id=CMP-AUTH
```

If multiple markers are present, the **first** in document order is authoritative.
A producer SHOULD NOT include more than one. A source identity marker yields an
identity declaration (Section 3.1), not a definition.

### 6.5 JSON document

The file MUST be a JSON [RFC8259] object. Its top-level `amark-id`, `amark-kind`,
and `amark-links` keys are interpreted per Section 3, exactly as in the YAML
binding (Section 6.3), including other `amark-` keys as attributes. Top-level keys
without the `amark-` prefix belong to the host file (for example a CloudFormation
template's `Resources`) and are ignored. A `links`
element is either a link string or a single-entry object (the JSON equivalents of
the two forms of Section 5.4). A file whose top-level value is not an object, or
which contains neither `amark-id` nor `amark-kind`, or which does not parse as
JSON, carries no AMARK metadata. JSON has no comments, so the identity-marker
fallback of Section 6.3 does not apply.

```json
{
  "AWSTemplateFormatVersion": "2010-09-09",
  "amark-id": "STACK-ORDERS",
  "amark-kind": "pipeline",
  "amark-links": ["contains:DB-ORDERS"],
  "Resources": {}
}
```

---

## 7. Canonicalization and comparison

Ids and names are compared after canonicalization: leading and trailing whitespace is trimmed,
then case is mapped as below. No other transformation is applied.

- **Ids** are canonicalized by mapping the US-ASCII letters `a`-`z` to `A`-`Z`
  (upper-casing) and are compared for equality octet-by-octet thereafter.
- **Names** (kinds and relationships) are canonicalized by mapping `A`-`Z` to
  `a`-`z` (lower-casing) and compared likewise.
- **`lifecycle` values** (Section 3.9) are canonicalized like names.
- **`technology` tokens** (Section 3.10): the value is split on `,`, each token is
  trimmed, and each token is canonicalized like a name.

Because the token grammars (Sections 5.2, 5.3) admit only US-ASCII, canonicalization
is locale-independent. Consumers MUST NOT apply Unicode case folding or
locale-sensitive case mapping to AMARK tokens.

A conforming consumer MUST store or emit ids in canonical (upper-case) form and
names in canonical (lower-case) form.

---

## 8. Processing model

A conforming consumer processes a corpus as follows.

### 8.1 Discovery

The consumer enumerates the files of each repository in the corpus. It MUST NOT
follow symbolic links that resolve outside the repository root (Section 10).
Directory junctions and other file-system redirections count as symbolic links.

A consumer SHOULD NOT descend into a version-control storage directory (`.git`,
`.hg`, `.svn`, `_darcs`).

#### 8.1.1 Excluded paths

A repository MAY contain marked-up files that are not part of its architecture: fixtures,
generated example repositories, vendored dependencies, or documentation that demonstrates the
format. A consumer SHOULD honour an `.amarkignore` file at the root of the scanned tree, listing
paths to exclude from discovery.

Each line is a pattern. Blank lines and lines beginning with `#` are ignored.
A pattern matches a path relative to the scanned root, using POSIX separators,
and matches a directory's contents as well as the directory itself. `*` is a
wildcard that also spans separators.
Matching is case-sensitive on every platform.

```
# example repositories generated for documentation
samples/
templates/
vendor/
```

Exclusion is a property of the scan, not of the artifacts: a file excluded from
one scan may be included by a scan rooted inside it. Producers SHOULD NOT rely on
exclusion for correctness: an id that must not collide should not be duplicated
in the first place.

### 8.2 Extraction

For each file, the consumer selects the binding (Section 6) and extracts at most one candidate
artifact, or one per `amark-artifacts` entry of a Markdown file (Section 6.2) or per document of
a YAML file (Section 6.3). A file that does not satisfy its binding is skipped (Section 6.1).
The consumer MUST canonicalize the `id` and every link `target` (Section 7) upon extraction.

### 8.3 Merging

Candidate artifacts are grouped by canonical id. For each id, the consumer forms a
single artifact by:

1. taking the `kind` from the definition, if any, and
2. forming the union of all `links` (de-duplicated per Section 3.4).

An identity declaration (kind absent) that shares an id with a definition
contributes its links, if any, and does not constitute a second definition. Two or
more **definitions** (kind present) of the same canonical id from distinct sources
are an id collision (Section 3.2).

These rules also apply across repository indexes. A consumer MUST retain enough
source information to detect collisions before collapsing candidates: two files
within one index are still distinct sources, and equal relative paths in two
repositories are distinct sources. A marker in one repository and its definition
in another do not constitute a collision.

### 8.4 Validation

Every id declared in a complete corpus (by any binding) MUST have exactly one
definition. When validating, a consumer MUST report every condition that
Section 8.6 lists as a validation error. In a corpus that is not complete, for example a single
repository, a declared id with no definition SHOULD be a warning instead. A consumer MAY offer a
non-strict mode in which dangling references (Section 8.5), declared ids with no definition in a
single repository and producer-conformance issues (unregistered, un-namespaced names,
Section 9.3) are reported as warnings, and a strict mode in which they are errors.

### 8.5 Reference resolution

A link whose canonical target matches the canonical id of an artifact in the index
is **resolved**. Otherwise it is a **dangling reference**. Within a single
repository, dangling references are expected (targets may be defined in another
repository or a central catalog) and SHOULD be treated as warnings. In a complete
corpus, a consumer MAY treat them as errors.

### 8.6 Error handling summary

- Unreadable or undecodable file -> skip (no artifact).
- Malformed or absent host-format metadata, including YAML that uses a tag or an
  alias (Section 10) -> skip (no artifact).
- Extracted artifact with an empty `id` -> validation error.
- `amark-artifacts` that is not a list -> skip (no artifact from the list).
- Front matter with both `amark-artifacts` and a top-level `amark-id` or
  `amark-kind` -> validation error.
- Non-string `id` or `kind`, or a malformed link (not a string of the form
  `relation:TARGET` or a single-entry string-to-string mapping, or a relationship
  that violates the name grammar of Section 5.3 and is not namespaced)
  -> validation error.
- Present, non-null `links` that is not a list, including `false`, `0`, `""`,
  and `{}` -> validation error. These values are not empty lists.
- `id` or link target that violates the grammar (Section 5.2) -> validation error.
- Declared id with no definition (no `kind` anywhere) -> validation error in a
  complete corpus. Otherwise warning, or error under a strict mode.
- Id collision -> validation error.
- Dangling reference -> warning, or error under a strict mode.
- Unregistered, un-namespaced or malformed `kind`, or an unregistered,
  un-namespaced relationship name -> warning, or error
  under a strict mode (producer conformance, Section 9.3).
- Unrecognized but namespaced `kind` or relationship -> accepted, treated as opaque.
- Unknown `amark-` member -> accepted as a custom attribute (Section 3.6).

---

## 9. Extensibility and registries

The value spaces for `kind` and `relationship` are **open**: this specification registers a core
set, and producers MAY introduce additional values under a private namespace.

### 9.1 Kind registry

Initial contents: Appendix A.

### 9.2 Relationship registry

Initial contents: Appendix B.

### 9.3 Private (namespaced) names

A producer that needs a kind or relationship not in a registry MUST use a
**private name** (Section 5.3): either the experimental prefix `x-` (for example
`x-message-queue`) or a reverse-DNS namespace ending in `.` followed by the local
name (for example `com.example.saga-step`). Un-namespaced names are reserved for
the registries. A producer MUST NOT coin new un-namespaced names.

A consumer MUST accept private names and treat them as opaque (Section 3.3, 3.5).

### 9.4 Registration procedure and change control

The registries are **Specification-controlled**: they are the kinds of
Appendix A, the relationships of Appendix B, the lifecycle values of Section 3.9
and the attribute names of Section 3.6, and they change only by a published revision of this
specification. The **provisional change controller** is Wolfberry AB, acting
through this specification's public repository. This designation lasts until a
formal registration authority is established, at which point control transfers
without changing any registered name.

A registration is proposed as an issue or change request against the
specification repository and SHOULD include the name, a one-line meaning, whether
it is directional, and any inverse.

Stability guarantees: a registered name, once published, MUST NOT be removed or
repurposed. It MAY be deprecated, and its meaning MAY be clarified but not
changed. A registry change therefore never makes a conforming document
non-conforming.

---

## 10. Security considerations

- **No code execution.** Extracting AMARK metadata MUST NOT execute repository content.
  Consumers MUST parse metadata as data only. A YAML parser MUST NOT construct
  objects from tags (for example `!!python/object`). Metadata that uses a tag
  other than the standard scalar, sequence and mapping tags is malformed
  (Section 8.6). Metadata that uses YAML aliases SHOULD be treated as malformed,
  because alias expansion can grow exponentially.
- **Untrusted input.** All ids, names, and link targets are untrusted. A consumer
  that renders them into another format (for example Mermaid, DOT, or HTML) MUST
  escape or validate them to prevent injection into the target format.
- **Path traversal.** During discovery (Section 8.1) a consumer MUST NOT follow
  symbolic links outside the repository root and MUST NOT read files outside the
  corpus it was asked to process.
- **Resource exhaustion.** A hostile or very large repository can produce large
  metadata. Consumers SHOULD bound the resources used per file and per corpus.
- **No secrets.** AMARK metadata is not a place for credentials. Ids and names are not
  secret and are frequently published in diagrams. Producers MUST NOT embed secrets
  in AMARK metadata.

---

## 11. References

### 11.1 Normative references

- [RFC2119] Bradner, S., "Key words for use in RFCs to Indicate Requirement
  Levels", BCP 14, RFC 2119, March 1997.
- [RFC8174] Leiba, B., "Ambiguity of Uppercase vs Lowercase in RFC 2119 Key Words",
  BCP 14, RFC 8174, May 2017.
- [RFC5234] Crocker, D. and P. Overell, "Augmented BNF for Syntax Specifications:
  ABNF", STD 68, RFC 5234, January 2008.
- [RFC7405] Kyzivat, P., "Case-Sensitive String Support in ABNF", RFC 7405,
  December 2014.
- [RFC3629] Yergeau, F., "UTF-8, a transformation format of ISO 10646", STD 63,
  RFC 3629, November 2003.
- [YAML] Ben-Kiki, O., Evans, C., and I. dot Net, "YAML Ain't Markup Language
  (YAML) Version 1.2", October 2009.
- [RFC8259] Bray, T., Ed., "The JavaScript Object Notation (JSON) Data
  Interchange Format", STD 90, RFC 8259, December 2017.

### 11.2 Informative references

- [PRIMER] "Architecture Markup Primer", this project
  (architecture-markup-primer.md).

---

## Appendix A. Registered kinds (initial)

The kinds below are a starting set. Anything else uses a private name (Section 9.3).

| Kind          | Meaning                                                       |
| ------------- | ------------------------------------------------------------ |
| `system`      | A system or bounded context.                                 |
| `component`   | A generic component. Also a service that combines backend and frontend. |
| `backend`     | A backend service (a refinement of `component`).             |
| `frontend`    | A frontend or user-interface application (a refinement of `component`). |
| `api`         | An API surface.                                              |
| `database`    | A database or datastore (relational or document).            |
| `storage`     | General or non-relational storage that is not a database (blob/object storage, file share, cache). |
| `queue`       | A message queue, topic, or stream.                           |
| `library`     | A shared library or internal package.                        |
| `pipeline`    | A build or delivery pipeline.                                |
| `test`        | A test or test suite.                                        |
| `external`    | A third-party or SaaS system with no repository of its own.  |
| `resource`    | A shared infrastructure resource (for example a Key Vault).  |
| `person`      | A human actor, user, or role that interacts with the system. |
| `document`    | A document.                                                  |
| `decision`    | An architecture decision record.                            |
| `requirement` | A requirement, user story, or specification item.           |
| `capability`  | A business capability or domain.                             |
| `event`       | A domain or integration event.                               |

## Appendix B. Registered relationships (initial)

All relationships are directed from the containing artifact to the target.

| Relationship         | Meaning                                        | Inverse         |
| -------------------- | ---------------------------------------------- | --------------- |
| `depends_on`         | Generic dependency on the target.              | -               |
| `contains`           | The target is a member of this artifact (for example a system's containers). | -   |
| `exposes`            | Provides the target API.                        | -               |
| `consumes`           | Calls the target API.                           | -               |
| `calls`              | Synchronously calls the target.                 | `called_by`     |
| `called_by`          | Is synchronously called by the target.          | `calls`         |
| `publishes_to`       | Publishes events/messages to the target queue or topic. | -       |
| `subscribes_to`      | Subscribes to / consumes events from the target queue or topic. | - |
| `implements`         | Fulfils the target requirement or contract.     | `implemented_by`|
| `implemented_by`     | Is fulfilled by the target.                     | `implements`    |
| `persists_to`        | Reads and writes data in the target store (database/storage). | -  |
| `reads_from`         | Reads data from the target (store, API, queue, file). | -         |
| `writes_to`          | Writes data to the target (store, API, queue, file).  | -         |
| `reads_secrets_from` | Reads secrets from the target resource.         | -               |
| `integrates_with`    | Integrates with the target external system.     | -               |
| `documents`          | Documents the target artifact.                  | -               |

A consumer MAY derive an inverse edge where an inverse is registered, but it MUST NOT
invent inverses for relationships that have none.

## Appendix C. Example (non-normative)

A backend service, its database, and an external dependency:

`architecture/components/orders-service.md`:

```markdown
---
amark-id: BE-ORDERS
amark-kind: backend
amark-text: Handles the order lifecycle
amark-owner: team-commerce
amark-links:
  - exposes:API-ORDERS
  - persists_to:DB-ORDERS
  - integrates_with:EXT-SERVICENOW
---

# Orders Service
```

`src/OrdersService.cs` (identity declaration only):

```csharp
// amark:id=BE-ORDERS
```

After merging, the artifact `BE-ORDERS` is a `backend` whose links are the union of
those declared. `EXT-SERVICENOW` may be defined in a central catalog. If it is
absent from the corpus, the `integrates_with` link is a dangling reference.

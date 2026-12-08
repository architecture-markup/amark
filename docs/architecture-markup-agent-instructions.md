---
amark-id: DOC-AM-AGENT-INSTRUCTIONS
amark-kind: document
amark-links:
  - documents:DOC-AM-SPEC
---

# Architecture Markup: Agent Instructions

**Audience:** an AI coding agent that adds Architecture Markup (AMARK) metadata to a
repository. Follow the steps in this file. The precise rules are in the
[AMARK specification](https://github.com/architecture-markup/amark/blob/main/docs/architecture-markup-spec.md).

> **For humans:** open the target repo in your agent and paste the prompt at the
> bottom of this file.

---

## Your task

1. Read the root `README.md`, the build and manifest files, and the configuration.
2. Add AMARK metadata to the **root `README.md`** describing the **system** and the
   services it contains.
3. Optionally (recommended) define each **service** so the graph is complete.
4. Report what you tagged and anything you were unsure about.

Record only what a human knows and a tool cannot infer. Do **not** list package
dependencies or internal module references (npm, PyPI, Maven, Go modules, NuGet).
Tools discover those from build files and imports.

---

## The format

AMARK metadata goes in Markdown front matter under **`amark-` prefixed keys**, which
never collide with the file's own keys:

- **`amark-id`**: a globally unique id, upper-case, prefixed by kind (below). Ids
  are case-insensitive.
- **`amark-kind`**: what the artifact is (below).
- **`amark-text`**: a one-line description (optional).
- **`amark-owner`**: the owning team or person (optional, a slug or email).
- **`amark-lifecycle`**: `planned`, `experimental`, `active`, `deprecated`, or
  `retired` (optional, omit it when unsure).
- **`amark-technology`**: comma-separated technology tokens with versions
  (`postgres-16`, `rabbitmq-3`). Set it **only where no build file states the
  platform**: databases, queues, storage, externals. Not on backends, frontends or
  libraries, whose build files state the stack.
- **`amark-links`**: a list of typed relationships, each written `relation:TARGET-ID`.
  `contains: BE-ORDERS` (with a space) is equivalent. Prefer the form without.

Source code declares identity only, via a comment marker: `// amark:id=BE-ORDERS`.
YAML and JSON files (Kubernetes manifests, CloudFormation and ARM templates) can
carry the same top-level `amark-` keys alongside their own. One Markdown file can
hold several artifacts listed under `amark-artifacts`, and a YAML file one per
`---` document.

### Ids and kinds

| Prefix | `amark-kind` | Use for                                        |
| ------ | ------------ | ---------------------------------------------- |
| `SYS-` | system       | The whole system / repository                  |
| `BE-`  | backend      | A backend service or worker (web API, background job) |
| `FE-`  | frontend     | A UI app (SPA, server-rendered web app, mobile app) |
| `CMP-` | component    | The generic kind. `backend` and `frontend` are special cases of it. Use it for a service that is both, or **when unsure whether it is `BE-` or `FE-`** |
| `API-` | api          | An API surface a service exposes               |
| `DB-`  | database     | A relational/document database                 |
| `STG-` | storage      | General/non-relational storage (blob, object store, file share, cache) |
| `QUE-` | queue        | A message queue, topic, or stream (RabbitMQ, Kafka, Service Bus) |
| `LIB-` | library      | A **shared/published** library (an npm/PyPI/Maven/NuGet package you own) |
| `EXT-` | external     | A third-party/SaaS system with no repo (Stripe, Salesforce, Twilio) |
| `KV-`  | resource     | A shared resource (secret store, config service) |
| `DEP-` | pipeline     | A deploy pipeline or IaC template                |

**Embed the system code in members' ids.** Ids are global across all repos, so
name a system's members `<PREFIX>-<SYSTEM>-<NAME>`: for `SYS-PEX`, write
`BE-PEX-ORDERS` and `CMP-PEX-SERVICE`, not a bare `BE-ORDERS` that collides
with another system's.

Shared `LIB-`, `EXT-` and `KV-` ids get no system segment. The segment only
prevents collisions. `contains:` links decide which system an artifact belongs
to. An id stays the same when its artifact moves.

The table is the common subset for a service repo. The full kind registry
(person, pipeline, requirement, capability, event and more) is Appendix A of the
spec. A concept it does not cover uses a namespaced kind (`x-...`). Pick the
kind that fits, and do not force a bad match.

### Relationships (prefer these)

| Relationship         | Meaning                                        |
| -------------------- | ---------------------------------------------- |
| `contains`           | The system contains this service               |
| `exposes`            | Provides this API                              |
| `consumes`           | Calls another service's API                    |
| `calls` / `called_by`| Synchronous call (inverse pair)                |
| `publishes_to` / `subscribes_to` | Publishes to / subscribes to a queue or topic |
| `persists_to`        | Reads and writes data in this store            |
| `reads_from`         | Reads data from this store/API/queue           |
| `writes_to`          | Writes data to this store/API/queue            |
| `reads_secrets_from` | Reads secrets from this secret store           |
| `integrates_with`    | Integrates with this external system           |
| `depends_on`         | Generic dependency (use when nothing fits)     |

Custom attributes: AMARK keeps any other `amark-<name>` key. Namespace an
organization-specific key (`amark-acme-team`) so it does not collide with future
AMARK fields.

---

## How to read a repository

- **The system** = the repo as a whole, or the top-level solution or workspace of
  its projects -> one `SYS-` artifact in the root README.
- **A service** = each runnable app or entry point (a `main`, a web server, a worker,
  a serverless function) -> a `BE-` artifact. A UI app -> `FE-`.
  Unsure which -> `CMP-`.
- **Databases** = ORM models/migrations or connection strings in config files
  (`.env`, `appsettings*.json`, `application.yml`, `settings.py`, ...) -> `DB-` artifacts,
  linked with `persists_to`.
- **Connection strings are often hidden in secrets.** When config holds only a
  secret *reference* (`@Microsoft.KeyVault(...)`, `{{resolve:secretsmanager:...}}`,
  a bare env-var name), the dependency still exists. Infer the target from the
  variable name, the client code or the docs, and declare it (`persists_to`,
  `integrates_with`). Add `reads_secrets_from` for the vault itself. These
  secret-hidden edges are links no tool can discover, so they matter most. If you
  cannot tell what the secret points to, flag it in your report instead of
  guessing.
- **External systems** = HTTP client base URLs pointing at other services, and
  third-party SDKs (payment, email, CRM, identity, secret-store clients) -> `EXT-`/`KV-`,
  linked with `integrates_with` / `reads_secrets_from`.
- **Owner** = take `amark-owner` from `CODEOWNERS`, the README, or package
  metadata (`author`, `maintainers`). Omit it when the repo does not say.
- **`docker-compose.yml`** and Kubernetes/Helm manifests list the services and
  their backing stores (databases, caches, queues).
- **Skip** internal libraries and package dependencies. Make a `LIB-` artifact
  only for a library you publish and share across repos.

---

## What to write

### 1. The root README (required): the system

Add front matter to the top of the root `README.md`. Example for a Commerce
platform with three services:

```markdown
---
amark-id: SYS-COMMERCE
amark-kind: system
amark-text: Commerce platform - orders, payments, and customer management.
amark-owner: team-commerce        # from CODEOWNERS/README; omit if unknown
amark-lifecycle: active           # omit rather than guess
amark-links:
  - contains:BE-COMMERCE-ORDERS
  - contains:BE-COMMERCE-PAYMENTS
  - contains:BE-COMMERCE-CUSTOMERS
  - integrates_with:EXT-STRIPE
  - reads_secrets_from:KV-SHARED-PROD
---

# Commerce Platform
...
```

In a repo with one service, the system may `contain` only that service.

### 2. Each service (recommended)

The root README holds only the system. Define each service it `contains` in one
of two ways:

**a. A per-service README** (if each service has its own folder/README):

```markdown
---
amark-id: BE-COMMERCE-ORDERS
amark-kind: backend
amark-text: Order lifecycle service (HTTP API).
amark-links:
  - exposes:API-COMMERCE-ORDERS
  - persists_to:DB-COMMERCE-ORDERS
  - consumes:API-COMMERCE-PAYMENTS
---
```

**b. An identity marker** in the service's entry point (`main.go`, `index.ts`,
`app.py`, `Program.cs`, ...), when there is no per-service README. Use the host
language's comment syntax:

```text
// amark:id=BE-COMMERCE-ORDERS      (C-style: Go, Java, JS/TS, C#, ...)
# amark:id=BE-COMMERCE-ORDERS       (hash: Python, Ruby, shell, YAML, ...)
```

Add a per-service README when you can, so the service gets a `kind` and `links`.

---

## Rules

- A file carries **at most one** artifact, unless it lists several under
  `amark-artifacts` (Markdown) or in `---` documents (YAML).
- **Code and IaC are the same artifact.** Give the deployment file (Bicep,
  Terraform, Kubernetes, ARM) the *same* id as the service, via a comment marker
  or a top-level `amark-id` key. Identity only: never add a second `amark-kind`
  for an id that already has a Markdown definition (that is a collision error).
- Reference external and shared ids (databases, SaaS, other repos' APIs), but do not
  redefine them.

---

## Validate (optional)

If the `amark` CLI is available, check your work:

```bash
amark validate .   # missing id, bad ids/links, collisions are errors
amark c4 .         # -> docs/architecture-markup/architecture-c4.md
```

- **Dangling link** warnings are expected when the target id lives in another
  repo or a central catalog. Keep those links.
- **Unregistered kind/relationship** warnings mean a typo or a name that should
  be namespaced (`x-...`). Fix them.
- Use one string target per link. List-valued mappings are invalid.
- Run `amark merge indexes/*.json --strict` once every repository's index is
  present.

See the [CLI guide](cli-guide.md) for exit codes and input/output contracts.

---

## Suggested prompt (paste this into your agent)

> Read
> https://raw.githubusercontent.com/architecture-markup/amark/main/docs/architecture-markup-agent-instructions.md
> and follow it to add Architecture Markup metadata to this repository. Show me
> the diff and list anything you were unsure of.

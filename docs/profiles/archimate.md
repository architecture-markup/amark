---
amark-id: DOC-ARCHIMATE-PROFILE
amark-kind: document
amark-links:
  - documents:DOC-AM-SPEC
---

# Architecture Markup: ArchiMate Profile

Maps the ArchiMate(R) modelling language onto AMARK using the `archimate.`
namespace. Use it if you model in ArchiMate, for example in Archi. ArchiMate is the TOGAF
modelling language, so this profile aligns with the [TOGAF profile](togaf.md).

## Elements by layer

### Motivation

| ArchiMate element | `amark-kind`            | Prefix |
| ----------------- | ----------------------- | ------ |
| Stakeholder       | `person` (core)         | `STK-` |
| Driver            | `archimate.driver`      | `DRV-` |
| Assessment        | `archimate.assessment`  | `ASS-` |
| Goal / Outcome    | `archimate.goal`        | `GOAL-`|
| Principle         | `archimate.principle`   | `PRIN-`|
| Requirement       | `requirement` (core)    | `REQ-` |
| Constraint        | `archimate.constraint`  | `CON-` |
| Value / Meaning   | `archimate.value`       | `VAL-` |

### Strategy

| ArchiMate element | `amark-kind`             | Prefix |
| ----------------- | ------------------------ | ------ |
| Resource          | `resource` (core)        | `RES-` |
| Capability        | `capability` (core)      | `CAP-` |
| Course of Action  | `archimate.course-of-action` | `COA-` |
| Value Stream      | `archimate.value-stream` | `VS-`  |

### Business

| ArchiMate element              | `amark-kind`                | Prefix |
| ------------------------------ | --------------------------- | ------ |
| Business Actor                 | `person` (core)             | `ACT-` |
| Business Role                  | `archimate.business-role`   | `ROLE-`|
| Business Service               | `archimate.business-service`| `BS-`  |
| Business Process               | `archimate.business-process`| `PROC-`|
| Business Function              | `archimate.business-function`| `BF-` |
| Business Event                 | `event` (core)              | `EVT-` |
| Business Object                | `archimate.business-object` | `BO-`  |
| Product / Contract             | `archimate.product`         | `PROD-`|

### Application

| ArchiMate element              | `amark-kind`                 | Prefix |
| ------------------------------ | ---------------------------- | ------ |
| Application Component          | `component` (core)           | `CMP-` |
| Application Service            | `api` (core)                 | `API-` |
| Application Function / Process | `archimate.application-function` | `AF-` |
| Application Interface          | `api` (core)                 | `API-` |
| Data Object                    | `archimate.data-object`      | `DO-`  |

### Technology & Physical

| ArchiMate element              | `amark-kind`                 | Prefix |
| ------------------------------ | ---------------------------- | ------ |
| Node                           | `archimate.node`             | `NODE-`|
| Device                         | `archimate.device`           | `DEV-` |
| System Software                | `archimate.system-software`  | `SSW-` |
| Technology Service             | `resource` (core)            | `RES-` |
| Artifact                       | `archimate.artifact`         | `ART-` |
| Communication Network / Path   | `archimate.network`          | `NET-` |
| Equipment / Facility           | `archimate.facility`         | `FAC-` |

### Implementation & Migration

| ArchiMate element | `amark-kind`             | Prefix |
| ----------------- | ------------------------ | ------ |
| Work Package      | `archimate.work-package` | `WP-`  |
| Deliverable       | `document` (core)        | `DOC-` |
| Plateau           | `archimate.plateau`      | `PLT-` |
| Gap               | `archimate.gap`          | `GAP-` |

## Relationships

| ArchiMate relationship | AMARK relationship            |
| ---------------------- | -------------------------- |
| Composition            | `contains` (core)          |
| Aggregation            | `archimate.aggregation`    |
| Assignment             | `archimate.assignment`     |
| Realization            | `implements` (core), `archimate.realization` |
| Serving                | `archimate.serving`        |
| Access                 | `archimate.access`         |
| Access (read)          | `reads_from`               |
| Access (write)         | `writes_to`                |
| Access (read/write)    | `persists_to`              |
| Influence              | `archimate.influence`      |
| Triggering             | `archimate.triggering`     |
| Flow                   | `archimate.flow`           |
| Specialization         | `archimate.specialization` |
| Association            | `documents` (core), the fallback for unmapped relationships |
| Serving (usage)        | `depends_on`, `consumes`, `calls`, `integrates_with` (core) |

## Worked example

```markdown
---
amark-id: BS-CLAIMS
amark-kind: archimate.business-service
amark-text: Claims handling business service.
amark-links:
  - archimate.serving:ACT-CUSTOMER
---
```

```markdown
---
amark-id: CMP-CLAIMS-APP
amark-kind: component
amark-links:
  - implements:BS-CLAIMS          # Realization
  - archimate.access:DO-CLAIM     # Access
  - archimate.triggering:EVT-CLAIM-FILED
---
```

## Export to ArchiMate

`amark export` converts the AMARK graph to the **ArchiMate Model Exchange File Format**
(the Open Group XML standard), which imports into Archi and most EA tools:

```bash
amark export .                         # ArchiMate 3.x Model Exchange File
```

How the export maps the graph:

- Artifacts become ArchiMate elements. Each core kind exports to the element below. Profile
  kinds map as listed in the CLI's element table (`ARCHIMATE_ELEMENT_TYPES` in
  `src/amark/cli.py`):

  | `amark-kind` | ArchiMate element |
  | --- | --- |
  | `person` | Business Actor |
  | `system` | Grouping |
  | `component`, `backend`, `frontend`, `library`, `external` | Application Component |
  | `api` | Application Service |
  | `pipeline` | Application Process |
  | `event` | Application Event |
  | `database`, `storage`, `queue` | System Software |
  | `resource` | Node |
  | `capability` | Capability |
  | `requirement` | Requirement |
  | `document` | Deliverable |

  `amark-text` becomes the element `documentation`.
- Links become ArchiMate relationships:
  - `consumes`, `depends_on`, `integrates_with` -> `Serving`, in provider->consumer
    direction.
  - `contains` -> `Composition`.
  - `implements`, `exposes` -> `Realization`.
  - `persists_to`, `reads_from`, `writes_to`, `reads_secrets_from`, `access` ->
    `Access`, with `accessType` Read/Write/ReadWrite where the direction is known.
    Access may only target a passive element (Artifact, Data Object, Business
    Object, Contract, Representation). To any other element, such as a database,
    the link becomes `Serving` from the target to the source.
- Kinds with no ArchiMate element (`decision`, `test`) are left out. Other
  unmapped kinds become `ApplicationComponent`.
- The `togaf.*`, `archimate.*` and cloud (`aws.*`/`azure.*`/`gcp.*`) profile kinds
  and relationships have explicit mappings. Any other namespaced name becomes
  `ApplicationComponent` (kinds) or `Association` (relationships).

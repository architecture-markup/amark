---
amark-id: DOC-TOGAF-PROFILE
amark-kind: document
amark-links:
  - documents:DOC-AM-SPEC
---

# Architecture Markup: TOGAF Profile

This profile maps the TOGAF content metamodel onto AMARK. For what a profile is,
see the [profiles overview](README.md).

- **Namespace:** `togaf.` (e.g. `togaf.business-service`, `togaf.realizes`).
- **Scope:** the metamodel entities and relationships. TOGAF as a process (ADM
  phases, gap analysis, roadmaps, stakeholder viewpoints) stays in your EA tooling.
  AMARK is the code-anchored source that feeds that tooling, not a replacement.

## Entity mapping

### Architecture Requirements & Motivation

| TOGAF entity            | `amark-kind`          | Prefix  |
| ----------------------- | --------------------- | ------- |
| Principle               | `togaf.principle`     | `PRIN-` |
| Requirement             | `requirement` (core)  | `REQ-`  |
| Constraint              | `togaf.constraint`    | `CON-`  |
| Assumption              | `togaf.assumption`    | `ASM-`  |
| Gap                     | `togaf.gap`           | `GAP-`  |
| Work Package            | `togaf.work-package`  | `WP-`   |
| Standard (SIB)          | `togaf.standard`      | `STD-`  |
| Architecture Decision   | `decision` (core)     | `ADR-`  |
| Goal / Objective        | `togaf.goal`          | `GOAL-` |

### Business Architecture

| TOGAF entity            | `amark-kind`             | Prefix   |
| ----------------------- | ------------------------ | -------- |
| Actor                   | `person` (core)          | `ACT-`   |
| Role                    | `togaf.role`             | `ROLE-`  |
| Organization Unit       | `togaf.org-unit`         | `ORG-`   |
| Business Capability     | `capability` (core)      | `CAP-`   |
| Value Stream            | `togaf.value-stream`     | `VS-`    |
| Business Service        | `togaf.business-service` | `BS-`    |
| Business Function       | `togaf.business-function`| `BF-`    |
| Business Process        | `togaf.process`          | `PROC-`  |
| Event                   | `event` (core)           | `EVT-`   |
| Product                 | `togaf.product`          | `PROD-`  |

### Data Architecture

| TOGAF entity            | `amark-kind`          | Prefix  |
| ----------------------- | --------------------- | ------- |
| Data Entity (logical)   | `togaf.data-entity`   | `DE-`   |
| Physical Data Component | `database` / `storage` (core) | `DB-` / `STG-` |

### Application Architecture

| TOGAF entity                    | `amark-kind`            | Prefix |
| ------------------------------- | ----------------------- | ------ |
| Logical Application Component   | `component` (core)      | `CMP-` |
| Physical Application Component  | `backend` / `frontend` (core) | `BE-` / `FE-` |
| Application / IS Service        | `api` (core)            | `API-` |

### Technology Architecture

| TOGAF entity                    | `amark-kind`               | Prefix  |
| ------------------------------- | -------------------------- | ------- |
| Physical Technology Component   | `resource` (core)          | `RES-` / `KV-` |
| Logical Technology Component    | `togaf.technology-component` | `TEC-` |
| Platform Service                | `togaf.platform-service`   | `PLAT-` |
| Technology Node / Device        | `togaf.node`               | `NODE-` |

### Governance & Building Blocks

| TOGAF entity              | `amark-kind`          | Prefix |
| ------------------------- | --------------------- | ------ |
| Deliverable / Document    | `document` (core)     | `DOC-` |
| Architecture Building Block (ABB) | `togaf.abb`   | `ABB-` |
| Solution Building Block (SBB)     | a concrete `system`/`component` (core) | `SYS-`/`CMP-` |

## Relationship mapping

Core relationships (spec Appendix B) are reused where they fit. `togaf.*` covers
TOGAF-specific meaning. All point from the artifact that holds the link to the
target.

| TOGAF relationship / matrix        | AMARK relationship          |
| ---------------------------------- | ------------------------ |
| is-composed-of / decomposes        | `contains` (core)        |
| realizes (component -> service)     | `togaf.realizes`         |
| serves / supports                  | `togaf.serves`           |
| accesses (application -> data, CRUD)| `togaf.accesses`         |
| governs (principle/standard ->)     | `togaf.governs`          |
| assigned-to (actor -> role/function)| `togaf.assigned-to`      |
| traces-to (requirement traceability)| `togaf.traces-to`       |
| resolves (work package -> gap)      | `togaf.resolves`         |
| provides / exposes a service       | `exposes` (core)         |
| consumes / communicates-with       | `consumes` / `integrates_with` (core) |
| stores / persists                  | `persists_to` (core)     |
| generic dependency                 | `depends_on` (core)      |
| documents                          | `documents` (core)       |

## Worked example

A business capability realized by an application and its data, plus a
requirement/gap/work-package chain. Each row is the front matter of one file.

| `amark-id`              | `amark-kind`             | `amark-text`                           | `amark-links`                                                                     |
| ----------------------- | ------------------------ | -------------------------------------- | --------------------------------------------------------------------------------- |
| `CAP-COMMERCE`          | `capability`             | Commerce: sell and fulfil orders.      | `contains:BS-ORDER-MGMT`                                                          |
| `BS-ORDER-MGMT`         | `togaf.business-service` | Order Management business service.     | `togaf.serves:CAP-COMMERCE`                                                       |
| `BE-ORDERS`             | `backend`                | Orders service (ASP.NET Core Web API). | `togaf.realizes:BS-ORDER-MGMT`, `togaf.accesses:DE-ORDER`, `persists_to:DB-ORDERS` |
| `DE-ORDER`              | `togaf.data-entity`      | Order (logical data entity).           | `implemented_by:DB-ORDERS`                                                        |
| `PRIN-SECURE-BY-DESIGN` | `togaf.principle`        | -                                      | `togaf.governs:BE-ORDERS`                                                         |
| `GAP-PCI-TOKENIZATION`  | `togaf.gap`              | Card data not yet tokenized.           | `togaf.traces-to:REQ-PCI`                                                         |
| `WP-TOKENIZE-PAYMENTS`  | `togaf.work-package`     | -                                      | `togaf.resolves:GAP-PCI-TOKENIZATION`                                             |

## ADM domain coverage

| ADM domain / phase                    | AMARK fit |
| ------------------------------------- | ------ |
| Application Architecture (C, app)     | **Strong**: lives in the repos and is discovered from them. |
| Technology Architecture (D)           | **Strong**: resources, storage, queues, deployment. |
| Requirements Management (centre)      | **Good**: `requirement` + `togaf.traces-to`/`implements`. |
| Governance (G/H)                      | **Partial**: `decision`/ADR, principles. No governance workflow. |
| Data Architecture (C, data)           | **Partial**: physical stores are in code. Logical entities are written by hand. |
| Business Architecture (B)             | **Partial**: capabilities/services/actors are written by hand. No code to discover them from. |
| Opportunities & Migration (E/F)       | **Weak**: gaps/work-packages can be recorded. No roadmap tooling. |

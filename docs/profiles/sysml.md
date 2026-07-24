---
amark-id: DOC-SYSML-PROFILE
amark-kind: document
amark-links:
  - documents:DOC-AM-SPEC
---

# Architecture Markup: SysML Profile

Maps the structural and requirements subset of SysML onto AMARK using the
`sysml.` namespace (spec Section 9.3).

**Scope:** AMARK describes static structure. SysML behavior (activities, state
machines, sequences, parametric evaluation) is out of scope. What maps is the
structural backbone and the requirements traceability. That is where MBSE meets
the code: the digital thread.

## Elements

| SysML element | `amark-kind` | Prefix |
| ------------- | ------------ | ------ |
| Block (system level) | `system` (core) | `SYS-` |
| Block (part/component) | `component` (core) | `CMP-` |
| Block (generic / physical) | `sysml.block` | `BLK-` |
| Interface Block | `api` (core) | `API-` |
| Constraint Block | `sysml.constraint-block` | `CB-` |
| Requirement | `requirement` (core) | `REQ-` |
| Test Case | `test` (core) | `TC-` |
| Actor | `person` (core) | `ACT-` |
| External system | `external` (core) | `EXT-` |

## Relationships

| SysML relationship | AMARK relationship | Notes |
| ------------------ | --------------- | ----- |
| Composition (BDD) | `contains` (core) | Part decomposition. |
| IBD connector / item flow | `calls`, `publishes_to`, `reads_from`, `writes_to` (core) | Pick by interaction style. |
| Satisfy | `implements` (core) | Design element satisfies a requirement. |
| Verify | `sysml.verifies` | Test case verifies a requirement. |
| Derive requirement | `sysml.derives` | Derived requirement -> source requirement. |
| Refine | `sysml.refines` | Element refines a requirement. |
| Allocate | `sysml.allocates` | Behavior/function allocated to a structure. |
| Trace | `sysml.traces` | Weak traceability. Prefer a stronger relation when one applies. |

## Worked example

```markdown
---
amark-id: REQ-BRAKE-LATENCY
amark-kind: requirement
amark-text: Brake command latency shall be under 50 ms end to end.
amark-links:
  - sysml.derives:REQ-SAFETY-STOP
---
```

```markdown
---
amark-id: CMP-BRAKE-CTRL
amark-kind: component
amark-text: Brake controller firmware component.
amark-links:
  - implements:REQ-BRAKE-LATENCY
  - contains:BLK-BRAKE-ACTUATOR-IF
---
```

```markdown
---
amark-id: TC-BRAKE-LATENCY
amark-kind: test
amark-links:
  - sysml.verifies:REQ-BRAKE-LATENCY
---
```

## The digital thread

In MBSE, the model repository (Cameo, Rhapsody) does not know where the code
lives. The AMARK identity marker in the source file is that link:

```c
// amark:id=CMP-BRAKE-CTRL
```

With the marker in the source and `implements`/`sysml.verifies` links in the
architecture files, you can trace a requirement from the SysML model through the
AMARK graph to the repository and file that implement and test it.
`amark impact REQ-BRAKE-LATENCY` lists what implements or verifies it, from the
reverse links.

## SysML v2

SysML v2 uses a textual notation (KerML), git-friendly storage, and a standard
API, which is close to how AMARK works. AMARK has no SysML v2 export.

# Architecture Markup: Profiles

A **profile** is a documented set of `kind` and relationship names that extend
Architecture Markup for a domain or framework, using AMARK namespacing (spec
Section 9.3). Profiles need no change to the core specification. Their namespaced
names validate under `amark validate` with no warnings. The core tooling treats
them as opaque.

| Profile | Namespace | Use it for |
| ------- | --------- | ---------- |
| [TOGAF](togaf.md) | `togaf.` | The TOGAF content metamodel (business/data/application/technology, requirements, governance). |
| [ArchiMate](archimate.md) | `archimate.` | Modelling in ArchiMate/Archi. Aligns with the TOGAF profile. |
| [C4](c4.md) | - (core kinds) | The C4 viewpoints. Documents the mapping `amark c4` renders. |
| [Cloud / Azure](cloud.md#azure) | `azure.` | Azure services (App Service, Functions, SQL, Service Bus, Key Vault, ...). |
| [Cloud / AWS](cloud.md#aws) | `aws.` | AWS services (ECS/Fargate, Lambda, RDS, DynamoDB, S3, SQS, Secrets Manager, ...). |
| [Cloud / GCP](cloud.md#gcp) | `gcp.` | Google Cloud services (Cloud Run, Functions, Cloud SQL, Pub/Sub, Secret Manager, ...). |
| [Backstage](backstage.md) | `backstage.` | Round-tripping with a Backstage software catalog (`amark import`/`export --format backstage`). |
| [4+1 View Model](4plus1.md) | - (core kinds) | Kruchten's viewpoints. Documents which views the AMARK graph serves and which stay prose. |
| [SysML](sysml.md) | `sysml.` | MBSE structural backbone + requirements traceability (satisfy/verify/derive). The digital thread to code. |

You can mix profiles: one repository can use core kinds, `togaf.*` and `azure.*`
together. To add your own profile, pick a namespace, reuse core kinds where they
fit, and document the mapping.

To export to an EA tool, see [Export to ArchiMate](archimate.md#export-to-archimate).

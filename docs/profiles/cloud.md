---
amark-id: DOC-CLOUD-PROFILE
amark-kind: document
amark-links:
  - documents:DOC-AM-SPEC
---

# Architecture Markup: Cloud Profiles (Azure, AWS, GCP)

These profiles map common cloud services onto AMARK, one namespace per cloud:
`azure.`, `aws.` and `gcp.`.

- A service that is a plain backend, database, storage or queue reuses a core
  kind, so `amark c4` renders it as Container, ContainerDb or ContainerQueue.
- Only a service that needs its own type gets a namespaced kind. It renders as a
  generic Container in C4 and maps to an ArchiMate element in `amark export`.

All three cloud profiles use these core relationships:

| Meaning                                    | AMARK relationship                      |
| ------------------------------------------ | --------------------------------------- |
| Reads secrets from a secret store          | `reads_secrets_from` (core)             |
| Stores data in a DB/storage                | `persists_to` (core)                    |
| Publishes to / subscribes to a queue/topic | `publishes_to` / `subscribes_to` (core) |
| Calls another service's API                | `consumes` (core)                       |

## Azure

| Azure service                    | `amark-kind`             | Prefix |
| -------------------------------- | ------------------------ | ------ |
| **Compute / hosting**            |                          |        |
| App Service / Web App            | `backend` (core)         | `BE-`  |
| Function App                     | `azure.function-app`     | `FN-`  |
| Container Apps                   | `backend` (core)         | `BE-`  |
| AKS (Kubernetes)                 | `azure.aks`              | `AKS-` |
| Virtual Machine                  | `azure.vm`               | `VM-`  |
| App Service Plan (host)          | `azure.app-service-plan` | `ASP-` |
| **Data / storage**               |                          |        |
| Azure SQL / SQL MI               | `database` (core)        | `DB-`  |
| Cosmos DB                        | `database` (core)        | `DB-`  |
| Storage Account - Blob / Files   | `storage` (core)         | `STG-` |
| Storage Account - Table          | `storage` (core)         | `STG-` |
| Azure Cache for Redis            | `azure.redis`            | `RED-` |
| **Messaging**                    |                          |        |
| Service Bus (queue/topic)        | `queue` (core)           | `QUE-` |
| Storage Queue                    | `queue` (core)           | `QUE-` |
| Event Hubs                       | `azure.event-hub`        | `EVH-` |
| Event Grid                       | `azure.event-grid`       | `EVG-` |
| **Integration / API / edge**     |                          |        |
| API Management                   | `api` (core)             | `API-` |
| Logic Apps                       | `azure.logic-app`        | `LOG-` |
| Front Door / Application Gateway | `azure.gateway`          | `GW-`  |
| **Security / identity / ops**    |                          |        |
| Key Vault                        | `resource` (core)        | `KV-`  |
| Managed Identity                 | `azure.managed-identity` | `MI-`  |
| Microsoft Entra ID (Azure AD)    | `external` (core)        | `EXT-` |
| Application Insights / Monitor   | `azure.app-insights`     | `AI-`  |

| Meaning                          | AMARK relationship         |
| -------------------------------- | -------------------------- |
| Runs on a host (plan/cluster/VM) | `azure.hosted_on`          |
| Deployed to a region/subscription | `azure.deployed_to`       |
| Authenticates with an identity   | `azure.authenticates_with` |

```markdown
---
amark-id: BE-ORDERS
amark-kind: backend
amark-text: Orders API (Azure App Service).
amark-links:
  - azure.hosted_on:ASP-COMMERCE
  - reads_secrets_from:KV-COMMERCE-PROD
  - persists_to:DB-ORDERS
  - publishes_to:QUE-ORDER-EVENTS
  - azure.authenticates_with:EXT-ENTRA
---
```

```markdown
---
amark-id: FN-ORDER-PROJECTION
amark-kind: azure.function-app
amark-text: Projects order events into the read model.
amark-links:
  - subscribes_to:QUE-ORDER-EVENTS
  - persists_to:DB-ORDERS-READ
---
```

## AWS

| AWS service                           | `amark-kind`         | Prefix |
| ------------------------------------- | -------------------- | ------ |
| **Compute / hosting**                 |                      |        |
| ECS / Fargate / App Runner            | `backend` (core)     | `BE-`  |
| Elastic Beanstalk                     | `backend` (core)     | `BE-`  |
| Lambda                                | `aws.lambda`         | `FN-`  |
| Step Functions                        | `aws.step-functions` | `SFN-` |
| EKS (Kubernetes)                      | `aws.eks`            | `EKS-` |
| EC2                                   | `aws.ec2`            | `EC2-` |
| **Data / storage**                    |                      |        |
| RDS / Aurora                          | `database` (core)    | `DB-`  |
| DynamoDB                              | `database` (core)    | `DB-`  |
| S3                                    | `storage` (core)     | `STG-` |
| EFS                                   | `storage` (core)     | `STG-` |
| ElastiCache (Redis)                   | `aws.elasticache`    | `CAC-` |
| **Messaging**                         |                      |        |
| SQS                                   | `queue` (core)       | `QUE-` |
| SNS                                   | `aws.sns`            | `SNS-` |
| Kinesis                               | `aws.kinesis`        | `KIN-` |
| EventBridge                           | `aws.eventbridge`    | `EVB-` |
| **Integration / API / edge**          |                      |        |
| API Gateway                           | `api` (core)         | `API-` |
| CloudFront (CDN)                      | `aws.cloudfront`     | `CDN-` |
| ALB / NLB                             | `aws.load-balancer`  | `LB-`  |
| **Security / identity / ops**         |                      |        |
| Secrets Manager / SSM Parameter Store | `resource` (core)    | `KV-`  |
| IAM Role                              | `aws.iam-role`       | `IAM-` |
| Cognito                               | `external` (core)    | `EXT-` |
| CloudWatch                            | `aws.cloudwatch`     | `CW-`  |

| Meaning                           | AMARK relationship |
| --------------------------------- | ------------------ |
| Runs on a host (cluster/instance) | `aws.hosted_on`    |
| Deployed to a region/account      | `aws.deployed_to`  |
| Assumes an IAM role               | `aws.assumes_role` |

```markdown
---
amark-id: BE-ORDERS
amark-kind: backend
amark-text: Orders API (on EKS).
amark-links:
  - aws.hosted_on:EKS-COMMERCE
  - reads_secrets_from:KV-COMMERCE
  - persists_to:DB-ORDERS
  - publishes_to:QUE-ORDER-EVENTS
  - aws.assumes_role:IAM-ORDERS
---
```

## GCP

| GCP service                       | `amark-kind`          | Prefix |
| --------------------------------- | --------------------- | ------ |
| **Compute / hosting**             |                       |        |
| Cloud Run                         | `backend` (core)      | `BE-`  |
| App Engine                        | `backend` (core)      | `BE-`  |
| Cloud Functions                   | `gcp.cloud-function`  | `FN-`  |
| Workflows                         | `gcp.workflows`       | `WF-`  |
| GKE (Kubernetes)                  | `gcp.gke`             | `GKE-` |
| Compute Engine                    | `gcp.compute-engine`  | `CE-`  |
| **Data / storage**                |                       |        |
| Cloud SQL                         | `database` (core)     | `DB-`  |
| Firestore / Datastore             | `database` (core)     | `DB-`  |
| Bigtable                          | `database` (core)     | `DB-`  |
| BigQuery                          | `gcp.bigquery`        | `BQ-`  |
| Cloud Storage (GCS)               | `storage` (core)      | `STG-` |
| Memorystore (Redis)               | `gcp.memorystore`     | `CAC-` |
| **Messaging**                     |                       |        |
| Pub/Sub                           | `queue` (core)        | `QUE-` |
| Cloud Tasks                       | `queue` (core)        | `QUE-` |
| **Integration / API / edge**      |                       |        |
| API Gateway / Apigee              | `api` (core)          | `API-` |
| Cloud Load Balancing              | `gcp.load-balancer`   | `LB-`  |
| Cloud CDN                         | `gcp.cdn`             | `CDN-` |
| **Security / identity / ops**     |                       |        |
| Secret Manager                    | `resource` (core)     | `KV-`  |
| IAM Service Account               | `gcp.service-account` | `SA-`  |
| Identity Platform / Firebase Auth | `external` (core)     | `EXT-` |
| Cloud Logging / Monitoring        | `gcp.monitoring`      | `MON-` |

| Meaning                           | AMARK relationship |
| --------------------------------- | ------------------ |
| Runs on a host (cluster/instance) | `gcp.hosted_on`    |
| Deployed to a project/region      | `gcp.deployed_to`  |
| Runs as a service account         | `gcp.runs_as`      |

```markdown
---
amark-id: BE-ORDERS
amark-kind: backend
amark-text: Orders API (Cloud Run).
amark-links:
  - reads_secrets_from:KV-COMMERCE
  - persists_to:DB-ORDERS
  - publishes_to:QUE-ORDER-EVENTS
  - gcp.runs_as:SA-ORDERS
---
```

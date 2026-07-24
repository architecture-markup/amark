---
amark-id: KV-SHARED-PROD
amark-kind: resource
amark-text: Shared Key Vault holding production secrets
amark-owner: platform-team
---

# Shared Production Key Vault

The shared Key Vault for production secrets. Components that read connection
strings or credentials from it link to this id:

```yaml
amark-links:
  - reads_secrets_from:KV-SHARED-PROD
```

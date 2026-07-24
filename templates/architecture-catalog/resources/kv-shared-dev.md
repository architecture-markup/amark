---
amark-id: KV-SHARED-DEV
amark-kind: resource
amark-text: Shared Key Vault holding non-production (dev/test) secrets
amark-owner: platform-team
---

# Shared Development Key Vault

The shared Key Vault for non-production secrets. Kept as a separate artifact from
`KV-SHARED-PROD` so environment boundaries show up in the graph.

```yaml
amark-links:
  - reads_secrets_from:KV-SHARED-DEV
```

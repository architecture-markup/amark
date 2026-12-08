# AMARK rules

Every repository follows these rules. Add, change or remove rules here. The
`introduce-amark` skill reads this file first, and its rules win over the
skill's own.

- `systems.md` reserves one short code per system. Every id of the system
  contains it: `BE-SHOP-API`.
- `externals/` defines each external service once, one file per `EXT-` id.
- Everything a system owns (`SYS-`, `BE-`, `API-`, `DB-`, ...) is defined in
  the system's own repository, never here.
- A shared Key Vault, database or queue is defined in the repository whose IaC
  creates it. Other repositories only link to it.

Id format and relationships: `docs/architecture-markup-agent-instructions.md` in
the AMARK project.

## Our rules

Add rules for your organization here, for example:

- Leave out `amark-technology`.
- Every artifact has an `amark-owner` from `systems.md`.

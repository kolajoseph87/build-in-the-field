# Discrepancy Review

This review aligns the implementation, tests, learning guide, and future Azure design.

| Earlier statement or behavior | Correction |
|---|---|
| SQLite provided durable replay protection without qualification. | SQLite now uses an atomic local claim, but the guide clearly states that live Azure needs a shared state service with conditional concurrency. |
| Invalid rows were described as quarantined, but only error metadata was stored. | Run-specific quarantine now stores the rejected synthetic record and error metadata. Audit summaries remain body-free. |
| A failed parse could leave a checksum in an unclear state. | Processing, completed, and failed states are recorded explicitly; a failed file can be safely retried after correction. |
| Two local workers could race before the checksum was inserted. | `BEGIN IMMEDIATE` and a checksum primary key serialize the claim. |
| Required or extra columns were not rejected at the file boundary. | The normalized schema must exactly match the approved schema. |
| File validation followed symbolic links and relied mainly on `.csv`. | Symbolic links and binary NUL bytes are rejected; live sender identity is still required. |
| Source filename was copied into audit evidence. | Audit evidence stores a SHA-256 hash of the filename instead. |
| The Azure plan treated Key Vault as automatically necessary. | Key Vault is used only when a secret cannot be removed; managed identity replaces storage credentials. |
| Local success could be read as Azure readiness. | Local and live Azure evidence are now explicitly separated. |

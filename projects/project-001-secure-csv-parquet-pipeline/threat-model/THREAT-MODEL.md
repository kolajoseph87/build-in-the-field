# Threat Model

| Threat | Control in this version | Remaining work for Azure |
|---|---|---|
| Fake or unexpected file | Regular-file, symbolic-link, extension, size, binary-content, and exact-schema checks | Approved upload identity, event-source validation, and private endpoint |
| Duplicate replay | SHA-256 plus an atomic SQLite claim for local concurrent workers | Shared Azure state with atomic create, ETags, lease expiry, and failure recovery |
| Header collision | Reject normalized duplicates | Alert source owner |
| Resource exhaustion | File, row, and field limits | Function timeout, memory limit, and rate limit |
| Sensitive logging | Audit summaries exclude raw rows and hash source filenames | Central redaction rules, access review, and alert-body validation |
| Unauthorized access | Local filesystem boundary | Entra ID, RBAC, managed identity, and network controls |
| Supply-chain compromise | Pinned dependencies | Dependabot, CodeQL, SBOM, and artifact signing |
| Silent row loss | Input/trusted/quarantine reconciliation | Azure Monitor metric and alert |

## Trust boundaries

1. CSV input is untrusted even when its sender is familiar.
2. Quarantine is sensitive and is not a public error folder.
3. Trusted Parquet is approved for analytics only after validation succeeds.
4. Audit logs must contain enough evidence to investigate without copying sensitive records.

## Corrected residual risks

- A `.csv` extension does not prove who uploaded the file. Live Azure identity and event-source checks remain mandatory.
- SHA-256 prevents exact-file replay but does not detect the same business record inside a different file.
- Local SQLite is not shared across Azure Function instances and must not be copied into the cloud design.
- Quarantine contains rejected records and must be treated as sensitive data, not as ordinary logs.
- A successful local run does not validate Azure RBAC, ACLs, private DNS, private endpoints, retry delivery, monitoring, or cost controls.

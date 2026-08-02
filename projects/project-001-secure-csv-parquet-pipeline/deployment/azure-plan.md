# Live Azure Deployment Plan

The next stage maps the tested local responsibilities to a controlled, non-production Azure environment. Local tests are necessary, but they do not prove that live identity, networking, encryption, monitoring, or retry behavior is correct.

| Local responsibility | Azure target |
|---|---|
| Input, quarantine, trusted folders | Azure Data Lake Storage Gen2 containers |
| Python command | Azure Function or container job |
| SQLite replay state | Azure Table Storage with atomic entity creation and ETag-guarded updates |
| Local identity | System-assigned managed identity |
| Audit JSON | Application Insights and protected audit storage |
| Local tests | GitHub Actions |

## Required live controls

1. Use a dedicated non-production resource group and approved Azure region.
2. Enable hierarchical namespace on the storage account.
3. Create separate `landing`, `quarantine`, `trusted`, and `audit` containers.
4. Disable anonymous blob access and Shared Key authorization where supported by the design.
5. Give the Function managed identity only the data actions required for its assigned containers.
6. Use directory ACLs when container-level Azure RBAC is broader than the required access.
7. Use event-based blob processing and verify that only the approved storage account and landing container can trigger work.
8. Store replay state in a shared service. Use atomic create and conditional ETag updates.
9. Keep raw CSV rows, quarantine records, and Parquet bodies out of Application Insights.
10. Use GitHub Actions OpenID Connect for deployment. Do not create a long-lived Azure client secret.
11. Set an Azure budget and alerts before deployment.
12. Validate teardown and confirm that no billable resource remains after the lab.

## Key Vault decision

Managed identity removes the need for storage keys and most application secrets. Key Vault should not be added merely to satisfy a diagram. Use it only for a remaining secret, such as a third-party signing key, and grant the Function access to that exact secret. Do not store CSV data, PHI, or large configuration bodies in Key Vault.

## Networking phases

- **Initial live validation:** identity-protected endpoints, anonymous access disabled, narrow RBAC, and synthetic data only.
- **Hardened validation:** Function VNet integration, storage private endpoints for both `blob` and `dfs`, private DNS, and public network access disabled after connectivity is proven.

Creating a private endpoint does not automatically disable the public endpoint. Both settings and DNS resolution must be verified.

## Live evidence

Record resource IDs as hashes or sanitized suffixes. Preserve:

- Bicep validation and `what-if` output;
- role assignments and ACL checks;
- storage public-access and Shared Key settings;
- Function managed-identity status;
- successful and denied pipeline runs;
- duplicate-event test results;
- audit-log redaction checks;
- alert delivery tests;
- cost snapshot and teardown confirmation.

No live deployment is included in the current local package. Azure resources must not be described as deployed until the commands have run successfully in the user's subscription.

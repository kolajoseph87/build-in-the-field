# Data Flow and Trust Boundaries

```mermaid
flowchart TD
    A["Untrusted CSV"] --> B["Source and size checks"]
    B --> C["Atomic checksum claim"]
    C --> D["Exact schema and row validation"]
    D -->|Valid| E["Run-specific partitioned Parquet"]
    D -->|Invalid| F["Protected run quarantine"]
    D --> G["Privacy-safe audit summary"]
```

The input boundary is untrusted. Only records that pass every enforced rule enter the trusted Parquet area. Quarantine is restricted because invalid records may still contain sensitive information. A run is published under one generated run directory only after parsing and output creation succeed.

## Live Azure boundary

```mermaid
flowchart LR
    A["Approved uploader"] --> B["ADLS landing"]
    B --> C["Azure Function identity"]
    C --> D["Shared replay state"]
    C --> E["Quarantine, trusted, audit"]
    C --> F["Azure Monitor metadata"]
```

The live Function must authenticate with managed identity. Network location alone does not grant permission. The shared replay state must make one atomic decision for every checksum before any trusted output is published.

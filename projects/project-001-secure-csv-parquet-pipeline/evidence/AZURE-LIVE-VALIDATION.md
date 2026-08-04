# Azure Live Validation

Validation date: August 4, 2026

Environment: Non-production development

Region: East US 2

Data classification: Synthetic training data only

## Result

Project 001 was deployed and validated successfully in Azure.

- 24 automated tests passed.
- The Azure Functions host started successfully on Flex Consumption.
- The Python `secure_csv_to_parquet` function was indexed successfully.
- Event Grid delivered a new landing-blob event to the Function.
- Managed identity accessed Blob, Queue, and Table storage without account keys.
- Application Insights and Log Analytics were connected.
- The source CSV contained four synthetic rows.
- Two valid rows were written as partitioned Parquet.
- Two invalid rows were written to quarantine.
- Privacy-safe audit summaries were written to the audit container.
- The audit record reported `status: completed`.
- A second upload with the same SHA-256 content produced no second completed audit run.
- Azure reported server-side encryption for the uploaded blob.

## Security controls demonstrated

- Microsoft Entra ID authentication for operator uploads
- System-assigned managed identity for the Function
- Shared Key access disabled
- Anonymous blob access disabled
- HTTPS and TLS 1.2 minimum
- Separate landing, trusted, quarantine, audit, and deployment containers
- Event Grid filtering limited to new objects in the landing container
- Checksum-based duplicate and replay protection
- Privacy-safe evidence without source rows or sensitive bodies
- Bounded Flex Consumption scaling
- Resource-group cost budget and alerts

## Discrepancies corrected during validation

1. Changed Bicep from subscription scope to the existing resource-group scope.
2. Corrected Bicep application-setting syntax.
3. Removed an undeclared Python blob-binding argument.
4. Enabled Python worker indexing.
5. Changed the default polling blob trigger to an Event Grid source, as required by Flex Consumption.
6. Used the protected blob-extension webhook for the Event Grid subscription.
7. Updated the GitHub OIDC workflow to use resource-group deployment commands.

## Boundaries

This validation used synthetic data in a controlled development environment. It does not claim production authorization, compliance certification, or approval to process sensitive information.

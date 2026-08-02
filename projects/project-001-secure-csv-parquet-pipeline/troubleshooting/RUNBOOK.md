# Operator Runbook

## A file is rejected before processing

Check whether it is a regular `.csv` file, is non-empty, fits the size limit, and contains safe unique headers.

## Rows appear in quarantine

Open the run's protected quarantine JSON and use `row_number`, `error_code`, and `field` to investigate. The quarantine file contains rejected records and must be handled as sensitive data. Do not paste row contents into tickets, chat, logs, or screenshots.

## The run says `skipped_duplicate`

The exact file checksum already completed successfully. Use `previous_run_id` to find the earlier audit record.

## Counts do not reconcile

Treat this as a processing failure. Do not publish the output until:

```text
input_rows = trusted_rows + quarantined_rows
```

## Recovery

Preserve the original landing file and audit evidence. Correct the source through an approved process, create a new file, and run it again. Do not edit trusted Parquet manually.

## A run remains in processing

Do not delete the state row simply to make the retry proceed. First check whether a run directory was published. The local code prevents a second worker from publishing the same checksum while the first claim is active. The Azure version must add lease expiry and ETag-protected recovery for abandoned claims.

## Azure troubleshooting boundary

If local tests pass but Azure fails, inspect managed-identity role assignments, Data Lake ACL traversal, private DNS for both `blob` and `dfs`, event-source filters, Table Storage ETags, Function timeout and memory, and Application Insights redaction. Do not replace managed identity with a storage key as a shortcut.

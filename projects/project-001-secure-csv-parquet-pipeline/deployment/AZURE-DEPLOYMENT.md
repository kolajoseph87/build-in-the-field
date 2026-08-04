# Project 001 Azure Deployment

This deployment uses East US 2, Azure Functions Flex Consumption, ADLS Gen2,
Azure Table Storage, managed identity, and Application Insights. Only synthetic
training data is permitted.

## Safety gates

1. Keep the resource group budget at $10 per month.
2. Run the local and Azure-specific tests.
3. Run `scripts/validate_azure.sh` and review the complete `what-if` result.
4. Deploy only when the preview contains the intended Project 001 resources.
5. Upload only `sample-data/mixed.csv` using Microsoft Entra authentication.
6. Never use storage account keys, SAS tokens, real PHI, or production files.

## Validation

```bash
python -m pip install --requirement requirements.txt
python -m pip install --requirement requirements-azure.txt
python -m pytest -q
python -m compileall src tests function_app.py
bash scripts/validate_azure.sh
```

## Deployment

```bash
bash scripts/deploy_azure.sh
```

Role assignments can take several minutes to propagate. If the first function
startup receives an authorization error, wait five minutes and retry; do not
replace managed identity with a storage key.

## Synthetic live test

Obtain the generated storage account name from the deployment output or Azure:

```bash
STORAGE_ACCOUNT="$(az storage account list --resource-group rg-build-field-p001-dev --query '[0].name' --output tsv)"

az storage blob upload \
  --auth-mode login \
  --account-name "$STORAGE_ACCOUNT" \
  --container-name landing \
  --name "mixed-$(date +%Y%m%d%H%M%S).csv" \
  --file sample-data/mixed.csv \
  --overwrite false
```

Check the outputs without downloading sensitive bodies:

```bash
for container in trusted quarantine audit
do
  az storage blob list \
    --auth-mode login \
    --account-name "$STORAGE_ACCOUNT" \
    --container-name "$container" \
    --query '[].name' \
    --output table
done
```

## Teardown

```bash
bash scripts/teardown_azure.sh
```

The teardown keeps the empty resource group and its budget so later Project 001
re-deployments remain protected. Verify that `az resource list` returns no rows.

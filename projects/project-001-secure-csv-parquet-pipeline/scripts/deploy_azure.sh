#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
operator_id="${AZURE_OPERATOR_PRINCIPAL_ID:-}"
if [[ -z "$operator_id" ]]; then
  operator_id="$(az ad signed-in-user show --query id --output tsv)"
fi

az provider register --namespace Microsoft.EventGrid --wait

deployment_json="$(az deployment group create \
  --name "p001-dev" \
  --resource-group rg-build-field-p001-dev \
  --template-file "$project_dir/infra/main.bicep" \
  --parameters \
    location=eastus2 \
    operatorPrincipalId="$operator_id" \
  --output json)"

function_name="$(printf '%s' "$deployment_json" | python3 -c 'import json,sys; print(json.load(sys.stdin)["properties"]["outputs"]["functionAppName"]["value"])')"
storage_name="$(printf '%s' "$deployment_json" | python3 -c 'import json,sys; print(json.load(sys.stdin)["properties"]["outputs"]["storageAccountName"]["value"])')"

cd "$project_dir"
python -m pip install --requirement requirements-azure.txt
func azure functionapp publish "$function_name" --python

storage_id="$(az storage account show --resource-group rg-build-field-p001-dev --name "$storage_name" --query id --output tsv)"
blob_extension_key="$(az functionapp keys list --resource-group rg-build-field-p001-dev --name "$function_name" --query systemKeys.blobs_extension --output tsv)"
test -n "$blob_extension_key"
webhook_url="https://${function_name}.azurewebsites.net/runtime/webhooks/blobs?functionName=Host.Functions.secure_csv_to_parquet&code=${blob_extension_key}"

az eventgrid event-subscription create \
  --name "p001-landing-blob-created" \
  --source-resource-id "$storage_id" \
  --endpoint-type webhook \
  --endpoint "$webhook_url" \
  --included-event-types Microsoft.Storage.BlobCreated \
  --subject-begins-with "/blobServices/default/containers/landing/" \
  --output none

unset blob_extension_key webhook_url

printf 'Function app: %s\n' "$function_name"

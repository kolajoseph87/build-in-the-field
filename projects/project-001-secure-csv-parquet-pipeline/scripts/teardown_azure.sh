#!/usr/bin/env bash
set -euo pipefail

resource_group="rg-build-field-p001-dev"

printf 'This deletes every Azure resource in %s but keeps the resource group and budget.\n' "$resource_group"
printf 'Type DELETE-P001 to continue: '
read -r confirmation
test "$confirmation" = "DELETE-P001"

az resource list \
  --resource-group "$resource_group" \
  --query '[].id' \
  --output tsv \
| while IFS= read -r resource_id
do
  if [[ -n "$resource_id" ]]; then
    az resource delete --ids "$resource_id"
  fi
done

az resource list --resource-group "$resource_group" --output table

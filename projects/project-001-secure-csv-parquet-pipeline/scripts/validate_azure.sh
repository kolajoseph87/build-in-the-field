#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
operator_id="$(az ad signed-in-user show --query id --output tsv)"

az bicep build --file "$project_dir/infra/main.bicep"

az deployment group validate \
  --name "p001-validate" \
  --resource-group rg-build-field-p001-dev \
  --template-file "$project_dir/infra/main.bicep" \
  --parameters \
    location=eastus2 \
    operatorPrincipalId="$operator_id"

az deployment group what-if \
  --name "p001-preview" \
  --resource-group rg-build-field-p001-dev \
  --template-file "$project_dir/infra/main.bicep" \
  --parameters \
    location=eastus2 \
    operatorPrincipalId="$operator_id"

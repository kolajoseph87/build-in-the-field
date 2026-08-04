from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BICEP = (ROOT / "infra" / "main.bicep").read_text(encoding="utf-8")
FUNCTION = (ROOT / "function_app.py").read_text(encoding="utf-8")
DEPLOY = (ROOT / "scripts" / "deploy_azure.sh").read_text(encoding="utf-8")
WORKFLOW = (ROOT.parents[1] / ".github" / "workflows" / "project-001-azure-deploy.yml").read_text(encoding="utf-8")


def test_deployment_is_nonproduction_and_bounded():
    assert "targetScope = 'resourceGroup'" in BICEP
    assert "param resourceGroupName string" not in BICEP
    assert "@allowed(['dev'])" in BICEP
    assert "maximumInstanceCount: 2" in BICEP
    assert "Standard_LRS" in BICEP


def test_storage_security_controls_are_present():
    assert "isHnsEnabled: true" in BICEP
    assert "allowBlobPublicAccess: false" in BICEP
    assert "allowSharedKeyAccess: false" in BICEP
    assert "defaultToOAuthAuthentication: true" in BICEP
    assert "minimumTlsVersion: 'TLS1_2'" in BICEP


def test_expected_data_boundaries_exist():
    for name in ("landing", "trusted", "quarantine", "audit"):
        assert f"name: '{name}'" in BICEP


def test_function_uses_managed_identity_and_python_312():
    assert "type: 'SystemAssigned'" in BICEP
    assert "version: '3.12'" in BICEP
    assert "name: 'AzureWebJobsStorage__credential'" in BICEP
    assert "name: 'PipelineStorage__credential'" in BICEP
    assert "value: 'managedidentity'" in BICEP


def test_function_has_no_anonymous_http_trigger():
    assert "blob_trigger" in FUNCTION
    assert 'source="EventGrid"' in FUNCTION
    assert "auth_level=func.AuthLevel.ANONYMOUS" not in FUNCTION


def test_blob_path_name_is_read_from_input_stream():
    assert "def secure_csv_to_parquet(input_blob: func.InputStream)" in FUNCTION
    assert "input_blob.name" in FUNCTION
    assert "input_blob: func.InputStream, name: str" not in FUNCTION


def test_flex_blob_trigger_uses_protected_webhook_subscription():
    assert "--endpoint-type webhook" in DEPLOY
    assert "/runtime/webhooks/blobs" in DEPLOY
    assert "systemKeys.blobs_extension" in DEPLOY
    assert "unset blob_extension_key webhook_url" in DEPLOY
    assert "--endpoint-type azurefunction" not in DEPLOY


def test_github_workflow_uses_resource_group_deployment_and_oidc():
    assert "id-token: write" in WORKFLOW
    assert "az deployment group validate" in WORKFLOW
    assert "az deployment sub" not in WORKFLOW
    assert "AZURE_PRINCIPAL_OBJECT_ID" in WORKFLOW
    assert "bash scripts/deploy_azure.sh" in WORKFLOW


def test_monitoring_does_not_enable_local_auth():
    assert "DisableLocalAuth: true" in BICEP
    assert "APPLICATIONINSIGHTS_AUTHENTICATION_STRING" in BICEP
    assert "AzureWebJobsFeatureFlags" in BICEP
    assert "EnableWorkerIndexing" in BICEP

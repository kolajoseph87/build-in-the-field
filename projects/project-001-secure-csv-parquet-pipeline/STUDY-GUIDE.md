# Build in the Field

## Project 001 Study Guide: Secure CSV-to-Parquet Pipeline

**Program:** 100 Secure AI, Cloud, and Data Engineering Projects  
**Audience:** Beginners, engineers, security teams, data teams, and instructors  
**Lab type:** Local Python lab plus a live, non-production Azure lab  
**Data rule:** Use only the fake sample data included with the project

---

## 1. What you will learn

By the end of this lab, you will understand how to:

- treat an uploaded file as untrusted;
- check a CSV file before using its data;
- keep good rows separate from bad rows;
- change approved rows into Parquet files;
- stop the same file from being processed twice;
- create safe audit evidence without copying private records into logs;
- run the pipeline on your computer;
- deploy the pipeline to Azure;
- use an Azure managed identity instead of a password or storage key;
- use Event Grid to tell an Azure Function that a new file arrived;
- check the result with the Azure CLI or Azure Portal;
- monitor cost; and
- remove Azure resources when the lab is finished.

You do not need to know Azure, Python, CSV, or Parquet before starting.

---

## 2. The big idea

Imagine a teacher receives a box of homework.

The teacher does not put every page into the “correct work” folder. The teacher checks every page first:

- Correct pages go into the **trusted** folder.
- Incorrect pages go into the **quarantine** folder.
- A small report records what happened.

That is what this pipeline does with data.

> A file is not trusted just because its name ends in `.csv`.

The pipeline checks the file, its column names, and every row before publishing trusted data.

---

## 3. Simple words used in this guide

| Word | Simple meaning |
|---|---|
| CSV | A text file that stores rows and columns, like a simple spreadsheet. |
| Row | One record in a file. |
| Column | One type of value, such as `visit_date`. |
| Header | The first row containing the column names. |
| Schema | The exact list of columns and data types the system expects. |
| Validation | Checking whether something follows the rules. |
| Trusted | Data that passed every required check. |
| Quarantine | A separate place for rejected data. It is not public and may still contain private information. |
| Parquet | A file format made for fast data analysis. |
| Partition | A folder that groups data, such as `year=2026/month=8/day=2`. |
| Hash | A fixed-size digital fingerprint made from data. |
| SHA-256 | The hash method used by this project. |
| Checksum | A hash used to identify the exact contents of a file. |
| Replay | Sending the same file again and trying to make the system process it twice. |
| Run ID | A new label created for one pipeline run. |
| Audit evidence | A safe report showing what the system did. |
| Azure resource group | A named box that holds related Azure resources. |
| Storage account | The Azure service that stores the files and shared state. |
| Container | A named area inside Azure Blob Storage. |
| Azure Function | Small code that Azure runs when an event happens. |
| Event Grid | Azure's event delivery service. It tells the Function when a new blob arrives. |
| Managed identity | An identity Azure gives to a resource so it can sign in without a stored password. |
| RBAC | Azure rules that say who can do what. |
| Bicep | A text language used to describe Azure resources. |
| Application Insights | Azure monitoring for application events, errors, and performance. |
| Flex Consumption | An Azure Functions plan that can start when work arrives and scale down when idle. |
| CLI | A command-line tool controlled by typed commands. |
| Portal | Azure's website with buttons and pages. |

---

## 4. The business story

Northstar Health Systems is a fake healthcare company used for training.

Hospitals send visit files. Some rows may be wrong. A bad date, unknown owner, broken cost, or unexpected column can damage reports. An attacker may also send a harmful or misleading file.

Northstar needs a pipeline that:

1. accepts only CSV files;
2. checks the whole file structure;
3. checks every row;
4. sends good rows to trusted storage;
5. sends bad rows to quarantine;
6. records counts and hashes for investigation; and
7. refuses an exact duplicate file.

This lab shows that design locally and in Azure.

---

## 5. Architecture

### 5.1 Local flow

```mermaid
flowchart TD
    A["Untrusted CSV"] --> B["File safety checks"]
    B --> C["Checksum claim"]
    C --> D["Schema and row checks"]
    D -->|Good row| E["Trusted Parquet"]
    D -->|Bad row| F["Quarantine"]
    D --> G["Safe audit summary"]
```

### 5.2 Azure flow

```mermaid
flowchart TD
    A["Approved person uploads CSV"] --> B["ADLS landing container"]
    B --> C["Event Grid notification"]
    C --> D["Python Azure Function"]
    D --> E["Shared checksum table"]
    D --> F["Trusted, quarantine, audit"]
    D --> G["Application Insights"]
```

### 5.3 What each Azure part does

| Azure part | Job in this lab |
|---|---|
| Resource group | Holds all Project 001 Azure resources. |
| ADLS Gen2 storage | Stores landing, trusted, quarantine, audit, and deployment data. |
| Landing container | Receives the untrusted CSV. |
| Trusted container | Receives approved Parquet files. |
| Quarantine container | Receives rejected rows. |
| Audit container | Receives privacy-safe run summaries. |
| Deployment container | Stores the Function deployment package. |
| Azure Table Storage | Makes one shared duplicate decision across Function workers. |
| Event Grid | Sends the new-blob event. |
| Azure Function | Runs the Python pipeline. |
| Managed identity | Lets the Function use storage without an account key. |
| Application Insights | Collects safe operational events and errors. |
| Log Analytics | Stores and queries monitoring data. |
| Budget | Warns when spending approaches the chosen amount. |

---

## 6. What the sample file contains

The lab uses:

```text
sample-data/mixed.csv
```

It contains four fake rows:

- two rows follow all rules;
- two rows break one or more rules.

Expected result:

```text
input_rows: 4
trusted_rows: 2
quarantined_rows: 2
```

This math must always be true:

```text
input rows = trusted rows + quarantined rows
```

For this file:

```text
4 = 2 + 2
```

If the numbers do not match, data may have disappeared. The run must not be treated as successful.

---

## 7. Before you start

You need:

- a Mac, Linux, or Windows computer;
- Git;
- Python;
- a GitHub account;
- an Azure subscription for the live part;
- Azure CLI;
- Azure Functions Core Tools; and
- Bicep, which Azure CLI can install.

The project was validated with Python 3.12 in GitHub and Azure. Use Python 3.12 locally when possible.

Check the tools:

```bash
git --version
python3 --version
az version
func --version
az bicep version
```

### What each command means

| Command | Meaning |
|---|---|
| `git --version` | Ask Git to print its installed version. |
| `python3 --version` | Ask Python to print its version. |
| `az version` | Show the Azure CLI version and installed extensions. |
| `func --version` | Show the Azure Functions Core Tools version. |
| `az bicep version` | Show the Bicep version used by Azure CLI. |

If `func` is missing on macOS:

```bash
brew tap azure/functions
brew trust azure/functions
brew install azure-functions-core-tools@4
func --version
```

Do not paste a line beginning with `#` into a shell that treats comments as commands. Run only the command lines.

---

## 8. Get the repository

### CLI method

```bash
cd ~/Projects
git clone https://github.com/kolajoseph87/build-in-the-field.git
cd ~/Projects/build-in-the-field/projects/project-001-secure-csv-parquet-pipeline
```

### Command explanation

#### `cd ~/Projects`

- `cd` means **change directory**.
- `~` means your home folder.
- This moves you into the `Projects` folder.

#### `git clone ...`

- `git` starts Git.
- `clone` copies a repository from GitHub.
- The URL tells Git which repository to copy.
- Git creates a new `build-in-the-field` folder.

#### The final `cd`

This enters Project 001 inside the larger 100-project repository.

### GitHub website method

1. Open the `build-in-the-field` repository on GitHub.
2. Select **Code**.
3. Select **Download ZIP**.
4. Open your Downloads folder.
5. Extract the ZIP.
6. Open the extracted folder in VS Code.
7. In VS Code, select **Terminal → New Terminal**.
8. Move into `projects/project-001-secure-csv-parquet-pipeline`.

Git clone is better for ongoing work because Git already knows which GitHub repository it came from.

---

## 9. Create a private Python workspace

Run:

```bash
python3 -m venv .venv
source .venv/bin/activate
which python
python --version
```

### What the commands mean

#### `python3 -m venv .venv`

- `python3` starts Python.
- `-m venv` asks Python to run its virtual-environment tool.
- `.venv` is the folder that will hold the private Python workspace.

A virtual environment is like a small toy box for this project. Packages installed here do not mix with packages from other projects.

#### `source .venv/bin/activate`

- `source` runs the activation file in your current terminal.
- After activation, `python` and `pip` point to this project's `.venv`.
- Your prompt normally shows `(.venv)`.

#### `which python`

This prints the exact Python file your terminal will use. The path should include this project's `.venv` folder.

#### `python --version`

This confirms the Python version inside the virtual environment.

To leave the environment later:

```bash
deactivate
```

---

## 10. Install the local packages

Run:

```bash
python -m pip install --upgrade pip
python -m pip install --requirement requirements.txt
```

### First command

```text
python -m pip install --upgrade pip
```

- `python -m pip` runs the package installer through the active Python.
- `install` means add a package.
- `--upgrade pip` asks for a newer pip version.

### Second command

```text
python -m pip install --requirement requirements.txt
```

- `--requirement` means read a list of packages from a file.
- `requirements.txt` is that list.
- The project installs PyArrow for Parquet and pytest for tests.

Using `python -m pip` helps ensure packages go into the same Python environment that will run the code.

---

## 11. Run the automated tests

Run:

```bash
python -m pytest -q
python -m compileall src tests function_app.py
```

Expected result:

```text
24 passed
```

### What `python -m pytest -q` means

- `python -m pytest` starts the pytest test tool.
- `-q` means quiet mode, so the output is shorter.
- A dot means a test passed.
- A failure means stop and fix the problem before deploying.

### What `compileall` means

- `compileall` asks Python to read the Python files and check their basic syntax.
- `src` checks the main code.
- `tests` checks the test code.
- `function_app.py` checks the Azure Function entry point.

Compilation does not prove the program is secure or correct. It only catches basic Python reading errors. That is why the tests are also required.

### Important tests in this lab

The tests confirm that the pipeline:

- processes a good file;
- quarantines bad rows;
- rejects missing columns;
- rejects unexpected columns;
- rejects a symbolic link;
- rejects a binary NUL byte;
- rejects too many columns;
- rejects a field that is too large;
- records failed runs;
- allows only one publisher during a duplicate race;
- creates trusted, quarantine, and audit cloud outputs;
- skips an exact cloud duplicate;
- rejects a non-CSV blob;
- creates the expected Azure boundaries;
- disables Shared Key and public blob access;
- uses managed identity;
- uses Python 3.12 in Azure;
- uses an Event Grid blob source for Flex Consumption; and
- uses GitHub OIDC settings in the deployment workflow.

---

## 12. Run the pipeline locally

Run:

```bash
python -m src.pipeline sample-data/mixed.csv --output-dir output
```

### Read the command from left to right

| Part | Meaning |
|---|---|
| `python` | Use the active Python. |
| `-m src.pipeline` | Run the `pipeline.py` module inside `src`. |
| `sample-data/mixed.csv` | This is the untrusted input file. |
| `--output-dir` | The next value is the output folder. |
| `output` | Put the local result here. |

Expected counts:

```text
input_rows: 4
trusted_rows: 2
quarantined_rows: 2
```

Inspect the generated files:

```bash
find output -maxdepth 8 -type f | sort
```

- `find output` searches inside `output`.
- `-maxdepth 8` prevents an endless deep search.
- `-type f` shows only files.
- `|` sends the list to the next command.
- `sort` puts the names in order.

The output should include:

```text
output/runs/<run-id>/trusted/
output/runs/<run-id>/quarantine/records.json
output/runs/<run-id>/audit/summary.json
```

The exact run ID will be different each time because the application generates it.

---

## 13. Understand the local security checks

### 13.1 File checks

The pipeline rejects:

- symbolic links;
- empty files;
- files that are too large;
- files without the `.csv` extension; and
- files containing a binary NUL byte.

Why? A filename alone cannot prove that a file is safe.

### 13.2 Header checks

The pipeline changes headers into one safe style. This is called normalization.

Example:

```text
Patient ID  -> patient_id
PATIENT-ID  -> patient_id
```

Those two original names become the same normalized name. That is a collision. The pipeline rejects the file because it cannot safely know which column should win.

### 13.3 Exact schema

The expected columns are:

```text
patient_id
visit_date
total_cost
facility_id
record_owner
```

A missing column is rejected. An extra column is also rejected. This stops an attacker or broken sender from quietly adding values such as `secret_note`.

### 13.4 Row checks

Each row must have approved values and valid data types. A bad row does not enter trusted storage. It goes to quarantine.

### 13.5 Duplicate protection

The local pipeline creates a SHA-256 checksum from the file bytes. SQLite makes one atomic claim for that checksum.

“Atomic” means the claim happens as one complete action. Two workers cannot both win the same claim.

Local SQLite is safe only for the local lab. Azure uses a shared table so all Function workers see the same duplicate decision.

### 13.6 Safe audit evidence

The audit summary contains:

- run ID;
- status;
- start and finish times;
- checksum;
- hashed filename;
- input count;
- trusted count; and
- quarantine count.

It does not copy the source rows into the audit summary.

---

## 14. Sign in to Azure

### CLI method

```bash
az login
az account list --query "[].{Name:name,State:state,Default:isDefault}" --output table
az account show --query "{Name:name,State:state,UserType:user.type}" --output table
```

### What the commands mean

#### `az login`

Opens a browser so you can sign in. Do not paste your Azure password into scripts or GitHub.

#### `az account list`

- `account list` asks Azure which subscriptions your identity can use.
- `--query` selects only the useful columns.
- `--output table` shows a readable table.

#### `az account show`

Shows the active subscription. The later commands use this active subscription.

### Portal method

1. Open [portal.azure.com](https://portal.azure.com/).
2. Sign in.
3. Select your profile in the top-right corner.
4. Select **Switch directory** if needed.
5. Search for **Subscriptions**.
6. Open the subscription you will use.
7. Confirm its status is **Active**.

Never place a subscription ID, tenant ID, access token, or password in a public repository.

---

## 15. Register the Azure service providers

Azure providers let a subscription create a type of resource.

### CLI method

```bash
for provider in Microsoft.Storage Microsoft.Web Microsoft.KeyVault Microsoft.Insights Microsoft.OperationalInsights Microsoft.ManagedIdentity Microsoft.EventGrid
do
  az provider register --namespace "$provider" --wait
done
```

### What this small loop means

- `for provider in ...` creates a list of provider names.
- `do` starts the repeated work.
- `az provider register` registers one provider.
- `--namespace "$provider"` uses the current name from the list.
- `--wait` waits for registration to finish.
- `done` ends the loop.

Check them:

```bash
az provider list --query "[?registrationState=='Registered'].namespace" --output table
```

### Portal method

1. Search for **Subscriptions**.
2. Open the lab subscription.
3. Select **Resource providers**.
4. Search for each provider name.
5. Select it.
6. Select **Register**.
7. Wait until the status says **Registered**.

---

## 16. Create the resource group

The resource group is the Azure box for this lab.

### CLI method

```bash
RG="rg-build-field-p001-dev"
LOCATION="eastus2"

az group create \
  --name "$RG" \
  --location "$LOCATION" \
  --tags environment=dev project=project-001 program=build-in-the-field data=synthetic-only
```

### Explain every part

| Part | Meaning |
|---|---|
| `RG=...` | Save the resource-group name in a short variable. |
| `LOCATION=...` | Save the Azure region in a variable. |
| `az group create` | Create or update a resource group. |
| `--name "$RG"` | Use the saved resource-group name. |
| `--location "$LOCATION"` | Store the resource-group record in East US 2. |
| `--tags` | Add labels for ownership, environment, program, project, and data type. |

The backslash `\` means the same command continues on the next line.

### Portal method

1. Search for **Resource groups**.
2. Select **Create**.
3. Choose the lab subscription.
4. Enter `rg-build-field-p001-dev`.
5. Select **East US 2**.
6. Open **Tags**.
7. Add the four tags shown in the CLI command.
8. Select **Review + create**.
9. Select **Create**.

---

## 17. Create the cost budget

The lab used a **$10 monthly warning budget**. A budget sends warnings. It is not a hard spending stop.

### Portal method — recommended for beginners

1. Open `rg-build-field-p001-dev`.
2. Select **Budgets** under Cost Management.
3. Select **Add**.
4. Name it `budget-build-field-p001-dev`.
5. Choose a monthly reset period.
6. Enter `10` as the amount.
7. Add an alert at 80% of actual cost.
8. Add an alert at 100% of forecast cost.
9. Enter your email address.
10. Create the budget.

### CLI method used in the lab

```bash
BUDGET_EMAIL="$(az account show --query user.name --output tsv)"
export BUDGET_EMAIL

NOTIFICATIONS="$(python3 -c 'import json, os; print(json.dumps({"Actual80":{"enabled":True,"operator":"GreaterThanOrEqualTo","threshold":80,"contact-emails":[os.environ["BUDGET_EMAIL"]],"contact-groups":[],"contact-roles":[]},"Forecast100":{"enabled":True,"operator":"GreaterThanOrEqualTo","threshold":100,"contact-emails":[os.environ["BUDGET_EMAIL"]],"contact-groups":[],"contact-roles":[]}}))')"

az consumption budget create-with-rg \
  --resource-group "$RG" \
  --budget-name "budget-build-field-p001-dev" \
  --amount 10 \
  --category Cost \
  --time-grain Monthly \
  --time-period '{"start-date":"YYYY-MM-01","end-date":"YYYY-MM-DD"}' \
  --notifications "$NOTIFICATIONS"
```

Replace the date placeholders with valid dates for your own lab period. The Portal is easier because it guides you through those dates.

---

## 18. Preview the Azure infrastructure before creating it

Return to the project folder:

```bash
cd ~/Projects/build-in-the-field/projects/project-001-secure-csv-parquet-pipeline
```

Run the safety checks:

```bash
python -m pip install --requirement requirements-azure.txt
python -m pytest -q
python -m compileall src tests function_app.py
bash scripts/validate_azure.sh
```

### What `requirements-azure.txt` does

It installs the Azure libraries used by the Function, including Azure Identity, Blob Storage, Table Storage, and Azure Functions.

### What `bash scripts/validate_azure.sh` does

The script performs three checks:

1. `az bicep build` checks that Bicep can turn the file into an Azure template.
2. `az deployment group validate` asks Azure whether the template is valid for this resource group.
3. `az deployment group what-if` previews what Azure plans to create or change.

Review the `what-if` output. The lab preview should contain only the intended Project 001 development resources.

The Bicep build creates `infra/main.json`. The repository ignores this generated file. Do not commit it.

### Portal method for the preview

The Portal can create each resource by hand, but it does not give you the same complete Bicep `what-if` review. For this lab, use the CLI validation even if you prefer Portal pages for inspection.

After the preview, you can open the resource group in the Portal and confirm no resources were created by `what-if`.

---

## 19. Deploy the Azure infrastructure and Function

Run:

```bash
bash scripts/deploy_azure.sh
```

### What the deployment script does

The script:

1. finds the signed-in person's Entra object ID;
2. registers Event Grid;
3. deploys `infra/main.bicep` into the resource group;
4. reads the generated Function and storage names;
5. installs the Azure Python packages;
6. publishes the Python Function;
7. reads the protected blob-extension system key;
8. creates the Event Grid webhook subscription;
9. removes the key from the shell variables; and
10. prints the Function name.

The script does not print the protected key.

### Resources created by Bicep

- ADLS Gen2 storage account;
- landing container;
- trusted container;
- quarantine container;
- audit container;
- deployment container;
- shared pipeline state table;
- Flex Consumption plan;
- Python 3.12 Function App;
- system-assigned managed identity;
- least-needed storage and monitoring roles;
- Application Insights; and
- Log Analytics workspace.

### Portal method

The easiest Portal path is to deploy the Bicep file instead of manually rebuilding 18 linked resources:

1. Search for **Deploy a custom template**.
2. Select **Build your own template in the editor**.
3. Load the generated `infra/main.json`, not the Bicep source.
4. Select the lab subscription and `rg-build-field-p001-dev`.
5. Set the location to `eastus2`.
6. Supply the approved operator's Entra object ID.
7. Select **Review + create**.
8. Read the validation result.
9. Select **Create** only if the scope is correct.
10. Publish `function_app.py` with VS Code or Functions Core Tools.
11. Create the Event Grid subscription using the protected blob webhook.

For this exact lab, the reviewed deployment script is safer and less error-prone than manually entering every linked setting.

---

## 20. Inspect the deployed resources

### CLI method

```bash
az resource list \
  --resource-group rg-build-field-p001-dev \
  --query "[].{Name:name,Type:type,Location:location}" \
  --output table
```

This means:

- list resources in the lab group;
- show only name, type, and location; and
- print a table.

Expected main resources:

- one storage account;
- one Log Analytics workspace;
- one Flex Consumption plan;
- one Application Insights resource; and
- one Function App.

### Portal method

1. Search for **Resource groups**.
2. Open `rg-build-field-p001-dev`.
3. Read the resource list.
4. Confirm every item has the Project 001 development tags.
5. Confirm the region is East US 2.

---

## 21. Check the Function and managed identity

Set the names from your deployment:

```bash
RG="rg-build-field-p001-dev"
APP="YOUR_FUNCTION_APP_NAME"
STORAGE="YOUR_STORAGE_ACCOUNT_NAME"
```

Replace the two `YOUR_...` values with the names Azure created.

List the Function:

```bash
az functionapp function list \
  --resource-group "$RG" \
  --name "$APP" \
  --query "[].{Function:name,Language:language}" \
  --output table
```

Expected Function:

```text
secure_csv_to_parquet
```

Check its Azure roles:

```bash
PRINCIPAL_ID="$(az functionapp identity show --resource-group "$RG" --name "$APP" --query principalId --output tsv)"

az role assignment list \
  --assignee "$PRINCIPAL_ID" \
  --all \
  --query "[].{Role:roleDefinitionName,Scope:scope}" \
  --output table
```

### What happens here

- The first command asks Azure for the Function's managed-identity ID.
- `$()` runs a command and saves its output.
- The second command lists roles assigned to that identity.

The lab uses Blob, Table, Queue, and monitoring roles. No storage account key is needed.

### Portal method

1. Open the Function App.
2. Select **Identity**.
3. Confirm **System assigned** is **On**.
4. Copy or view the Object ID.
5. Open the storage account.
6. Select **Access control (IAM)**.
7. Select **Role assignments**.
8. Filter by the Function name.
9. Confirm its storage roles.
10. Open Application Insights and confirm the monitoring role if needed.

Role changes can take time to spread through Azure. Wait several minutes before changing the design or adding a secret.

---

## 22. Check storage security

### CLI method

```bash
az storage account show \
  --resource-group "$RG" \
  --name "$STORAGE" \
  --query "{Hns:isHnsEnabled,SharedKey:allowSharedKeyAccess,PublicBlob:allowBlobPublicAccess,HttpsOnly:enableHttpsTrafficOnly,MinTls:minimumTlsVersion}" \
  --output table
```

Expected ideas:

- hierarchical namespace is enabled;
- Shared Key is disabled;
- public blob access is disabled;
- HTTPS is required; and
- the minimum TLS version is 1.2.

### Portal method

1. Open the storage account.
2. Select **Configuration**.
3. Confirm **Hierarchical namespace** is enabled.
4. Confirm **Allow Blob anonymous access** is disabled.
5. Confirm **Allow storage account key access** is disabled.
6. Confirm **Secure transfer required** is enabled.
7. Confirm **Minimum TLS version** is 1.2 or higher.

Do not turn Shared Key back on just because an identity role has not finished spreading.

---

## 23. Check the containers

### CLI method

```bash
for CONTAINER in landing trusted quarantine audit deployments
do
  echo "Container: $CONTAINER"
  az storage blob list \
    --auth-mode login \
    --account-name "$STORAGE" \
    --container-name "$CONTAINER" \
    --query "[].{Name:name,Size:properties.contentLength}" \
    --output table
done
```

### Important command parts

- `--auth-mode login` uses your Microsoft Entra login.
- It does not use a storage account key.
- The loop repeats the list command for each container.

### Portal method

1. Open the storage account.
2. Select **Storage browser**.
3. Select **Blob containers**.
4. Confirm the five containers exist.
5. Use **Authentication method: Microsoft Entra user account** if the Portal asks.

Azure management roles such as Owner do not always give blob-data access by themselves. A blob-data role is required for Entra-based data access.

---

## 24. Check Event Grid

### CLI method

```bash
STORAGE_ID="$(az storage account show --resource-group "$RG" --name "$STORAGE" --query id --output tsv)"

az eventgrid event-subscription list \
  --source-resource-id "$STORAGE_ID" \
  --query "[].{Name:name,State:provisioningState,EndpointType:destination.endpointType}" \
  --output table
```

Expected subscription:

```text
p001-landing-blob-created
```

Its state should be `Succeeded`.

### Portal method

1. Open the storage account.
2. Select **Events**.
3. Select **Event Subscriptions**.
4. Open `p001-landing-blob-created`.
5. Confirm the event type is **Blob Created**.
6. Confirm the subject begins with the landing-container path.
7. Confirm the endpoint is the Function's protected blob webhook.

### Why Event Grid is required here

Flex Consumption supports the event-based Blob trigger. It does not use the old container-polling source for this design. The Python decorator therefore includes `source="EventGrid"`.

---

## 25. Upload the live sample CSV

Make sure you are in the project folder:

```bash
cd ~/Projects/build-in-the-field/projects/project-001-secure-csv-parquet-pipeline
```

Create a unique blob name and upload:

```bash
UPLOAD_NAME="mixed-$(date -u +%Y%m%dT%H%M%SZ).csv"

az storage blob upload \
  --auth-mode login \
  --account-name "$STORAGE" \
  --container-name landing \
  --name "$UPLOAD_NAME" \
  --file sample-data/mixed.csv \
  --overwrite false
```

### Explain every important part

| Part | Meaning |
|---|---|
| `date -u` | Use the current UTC time. |
| `+%Y%m%dT%H%M%SZ` | Format time into a safe filename. |
| `UPLOAD_NAME=...` | Save the new unique blob name. |
| `blob upload` | Send one file to Blob Storage. |
| `--auth-mode login` | Use Entra ID, not a key. |
| `--container-name landing` | Put the untrusted file in landing. |
| `--name` | Set its Azure blob name. |
| `--file` | Choose the local file. |
| `--overwrite false` | Refuse to replace an existing blob with the same name. |

### Portal method

1. Open the storage account.
2. Select **Storage browser → Blob containers → landing**.
3. Select **Upload**.
4. Choose `sample-data/mixed.csv` from your computer.
5. Give it a unique name if needed.
6. Do not enable overwrite.
7. Select **Upload**.

The upload creates a Blob Created event. Event Grid sends that event to the Function.

---

## 26. Confirm the live result

Wait a short time, then run:

```bash
for CONTAINER in landing trusted quarantine audit
do
  echo "Container: $CONTAINER"
  az storage blob list \
    --auth-mode login \
    --account-name "$STORAGE" \
    --container-name "$CONTAINER" \
    --query "[].{Name:name,Size:properties.contentLength}" \
    --output table
done
```

Expected result:

- `landing` contains the uploaded CSV;
- `trusted` contains two partitioned Parquet files;
- `quarantine` contains `records.json`; and
- `audit` contains `summary.json` and `cloud-summary.json`.

Example trusted path:

```text
runs/<run-id>/year=2026/month=8/day=2/part-0.parquet
```

### Why two Parquet files appeared

The two valid sample rows have different visit dates. The pipeline groups them by year, month, and day. Each date partition receives its approved row.

### Portal method

Open each container through **Storage browser**. Confirm names and sizes. Do not copy quarantine row bodies into tickets, screenshots, chat, or logs.

---

## 27. Read the safe audit summary

Find the cloud summary:

```bash
SUMMARY_NAME="$(az storage blob list \
  --auth-mode login \
  --account-name "$STORAGE" \
  --container-name audit \
  --query "[?ends_with(name, 'cloud-summary.json')].name | [0]" \
  --output tsv)"
```

Download it to a temporary file:

```bash
az storage blob download \
  --auth-mode login \
  --account-name "$STORAGE" \
  --container-name audit \
  --name "$SUMMARY_NAME" \
  --file /tmp/p001-cloud-summary.json \
  --overwrite
```

Print readable JSON:

```bash
python -m json.tool /tmp/p001-cloud-summary.json
```

Expected business result:

```text
status: completed
input_rows: 4
trusted_rows: 2
quarantined_rows: 2
```

The source filename is hashed. Raw rows are not copied into this summary.

### Portal method

1. Open the `audit` container.
2. Open the latest `runs/<run-id>` folder.
3. Select `cloud-summary.json`.
4. Select **Download**.
5. Open it in VS Code.
6. Check only the safe summary values.

---

## 28. Test duplicate protection

Upload the exact same local bytes under a new blob name:

```bash
DUPLICATE_NAME="duplicate-$(date -u +%Y%m%dT%H%M%SZ).csv"

az storage blob upload \
  --auth-mode login \
  --account-name "$STORAGE" \
  --container-name landing \
  --name "$DUPLICATE_NAME" \
  --file sample-data/mixed.csv \
  --overwrite false
```

Then count completed cloud summaries:

```bash
az storage blob list \
  --auth-mode login \
  --account-name "$STORAGE" \
  --container-name audit \
  --query "[?ends_with(name, 'cloud-summary.json')].name" \
  --output table
```

The duplicate has the same SHA-256 checksum. The shared state table sees that checksum and skips a second completed publication.

Important limit: checksum protection stops an exact file replay. It does not find the same business record hidden inside a different file with different bytes.

---

## 29. Check Application Insights

### CLI method

Install the CLI extension once if needed:

```bash
az extension add --name application-insights --allow-preview true
```

Query recent exceptions:

```bash
az monitor app-insights query \
  --resource-group "$RG" \
  --app "YOUR_APPLICATION_INSIGHTS_NAME" \
  --analytics-query "exceptions | where timestamp > ago(2h) | project timestamp, type, outerMessage, innermostMessage | order by timestamp desc" \
  --output table
```

No rows means the query found no exceptions in that time window. It does not by itself prove that every operation succeeded.

### Portal method

1. Open the Function App.
2. Select **Application Insights**.
3. Select **View Application Insights data**.
4. Select **Logs**.
5. Run:

```kusto
exceptions
| where timestamp > ago(2h)
| project timestamp, type, outerMessage, innermostMessage
| order by timestamp desc
```

Do not log CSV bodies, trusted records, quarantine records, secrets, tokens, or storage keys.

---

## 30. GitHub Actions

The repository contains two workflows.

### 30.1 Security CI

File:

```text
.github/workflows/project-001-ci.yml
```

It runs when Project 001 changes on a pull request or on `main`. It:

1. checks out the exact repository source;
2. installs Python 3.12;
3. installs packages;
4. compiles Python;
5. runs the tests; and
6. scans tracked files for common credential patterns.

### 30.2 Azure deployment workflow

File:

```text
.github/workflows/project-001-azure-deploy.yml
```

It starts only when a person selects **Run workflow**. It is not automatic.

It is designed for GitHub OIDC. OIDC gives GitHub a short-lived Azure login. Do not create a long-lived Azure client secret for this workflow.

Before using it, configure:

- GitHub environment `project-001-dev`;
- an Azure application or user-assigned identity with a federated credential;
- narrow Azure roles; and
- these GitHub environment variables:
  - `AZURE_CLIENT_ID`
  - `AZURE_TENANT_ID`
  - `AZURE_SUBSCRIPTION_ID`
  - `AZURE_PRINCIPAL_OBJECT_ID`

These identifiers are not passwords, but keep environment details out of public training screenshots when they are not needed.

### Portal and GitHub website method

1. In GitHub, open **Settings → Environments**.
2. Create `project-001-dev`.
3. Add required reviewers if your plan supports them.
4. Add the four variables.
5. In Azure Portal, open **Microsoft Entra ID → App registrations**.
6. Open the deployment application.
7. Select **Certificates & secrets → Federated credentials**.
8. Add a GitHub Actions credential bound to this repository and environment.
9. Assign only the Azure roles required for the deployment.
10. Return to GitHub **Actions → Project 001 Azure Deploy → Run workflow**.

OIDC setup is a separate security task. Do not run the deployment workflow until its identity and roles have been reviewed.

---

## 31. Common errors and simple fixes

### Error: `cannot import name 'UTC' from datetime`

**Meaning:** The code used a Python feature not available in Python 3.10.

**Fix used:** Replace `UTC` with `timezone.utc`, or use Python 3.12 to match Azure and GitHub.

### Error: `func: command not found`

**Meaning:** Azure Functions Core Tools is not installed or not linked.

**Fix:** Install version 4 and run `func --version`.

### Error: Function deployment succeeds, but no Function appears

**Meaning:** The Python worker may not have indexed the decorator-based Function.

**Fix used by the lab:** Enable worker indexing and ensure the Function signature matches its binding.

### Error: Flex Consumption rejects `FUNCTIONS_WORKER_RUNTIME`

**Meaning:** Flex manages runtime settings through `functionAppConfig`. That old app-setting edit is invalid here.

**Fix:** Do not force `FUNCTIONS_WORKER_RUNTIME` through that command. Keep the Bicep runtime set to Python 3.12.

### Error: `az functionapp log tail` is not recognized

**Meaning:** That command path is not supported in the installed CLI for this Flex app.

**Fix:** Use Application Insights queries or the Portal's Application Insights views.

### Error: Log stream is not supported for Linux Flex

**Meaning:** Core Tools cannot provide that terminal stream for this plan.

**Fix:** Use Application Insights Live Metrics or Logs in the Portal.

### Error: Event Grid says the Azure Function trigger is unsupported

**Meaning:** Event Grid's `azurefunction` destination accepts an Event Grid trigger, not this Blob trigger.

**Fix used:** Create a webhook destination pointing to the protected blobs-extension webhook.

### Error: Upload works but no output appears

Check in this order:

1. The Function is listed.
2. The Event Grid subscription state is `Succeeded`.
3. The event filter points to `landing`.
4. The Function identity has storage data roles.
5. Role assignments have had time to spread.
6. Application Insights has no startup or authorization error.
7. The file ends with `.csv`.
8. The exact file checksum was not processed earlier.

### Error: `AuthorizationPermissionMismatch`

**Meaning:** Your signed-in identity or Function identity lacks a data role, or the new role has not spread yet.

**Fix:** Assign the narrow blob-data role at the correct scope and wait. Do not enable Shared Key as a shortcut.

### Error: `main.json` appears as an untracked file

**Meaning:** `az bicep build` generated an ARM JSON file.

**Fix:** Keep this path in the repository's `.gitignore`:

```text
projects/project-001-secure-csv-parquet-pipeline/infra/main.json
```

Do not commit generated output when the reviewed Bicep source is the real source file.

---

## 32. Security controls and the problem each one solves

| Control | Problem it helps stop |
|---|---|
| Exact schema | Hidden, missing, or unexpected columns. |
| Header collision check | Two confusing columns becoming one safe name. |
| Row validation | Broken values entering analytics. |
| Quarantine | Rejected data mixing with trusted data. |
| SHA-256 claim | Exact duplicate processing and replay. |
| Reconciliation | Silent loss of rows. |
| Generated output paths | Untrusted filenames controlling storage paths. |
| Hashed source filename | Raw filename leaking through audit evidence. |
| Managed identity | Stored passwords and storage keys. |
| Shared Key disabled | Key-based access bypassing the identity design. |
| Anonymous access disabled | Public reading of blobs. |
| HTTPS and TLS 1.2 | Network eavesdropping and weak transport. |
| Separate containers | Mixing untrusted, trusted, rejected, and audit data. |
| Event Grid landing filter | Unrelated blob events starting the Function. |
| Bounded Function scaling | Surprise cost and uncontrolled worker growth. |
| Application Insights | Missing operational evidence. |
| $10 budget alerts | Spending surprises. |
| Synthetic-only data | Real patient or customer information entering a training lab. |

---

## 33. Remaining risks

This is a strong training lab, not a production healthcare system.

Important remaining work includes:

- private endpoints and private DNS;
- default-deny storage networking;
- Defender for Storage malware scanning if approved and budgeted;
- stronger data-retention and deletion rules;
- separate identities for operators and automation;
- tighter container-level roles;
- alert rules for failures and missing audit evidence;
- software supply-chain scanning, SBOMs, and artifact signing;
- business-level duplicate detection, not only exact-file checks;
- production retry, recovery, and dead-letter testing;
- formal privacy, legal, risk, and compliance review; and
- a full production threat model.

Never claim that completing this lab grants HIPAA compliance, compliance certification, or production approval.

---

## 34. Teardown and cost protection

When you finish showing the live lab, remove resources you no longer need.

### Safe project script

```bash
cd ~/Projects/build-in-the-field/projects/project-001-secure-csv-parquet-pipeline
bash scripts/teardown_azure.sh
```

The script:

1. prints exactly what it will delete;
2. asks you to type `DELETE-P001`;
3. deletes resources inside the lab resource group; and
4. keeps the empty resource group and its budget.

This is destructive. Run it only when you want to remove the live lab resources.

Verify the result:

```bash
az resource list \
  --resource-group rg-build-field-p001-dev \
  --query "[].{Name:name,Type:type}" \
  --output table
```

No rows means no ordinary resources remain in the group.

### Portal method

To remove selected resources:

1. Open `rg-build-field-p001-dev`.
2. Select the Function, plan, storage, Application Insights, and Log Analytics resources.
3. Select **Delete**.
4. Read the list carefully.
5. Confirm deletion.
6. Keep the resource group and budget if you plan to redeploy.

To remove everything, including the resource group and its budget:

1. Open the resource group.
2. Select **Delete resource group**.
3. Enter the exact group name.
4. Confirm only after checking the target.

Deleting the whole resource group is broader than the provided teardown script.

---

## 35. Instructor teaching plan

### Suggested length: 4 hours

| Time | Topic | Student action |
|---|---|---|
| 0:00–0:20 | Business story and simple words | Explain trusted and quarantine with the homework analogy. |
| 0:20–0:45 | Architecture | Draw the local and Azure flows. |
| 0:45–1:15 | Local setup | Create `.venv`, install packages, run tests. |
| 1:15–1:45 | Local pipeline | Run the sample and inspect outputs. |
| 1:45–2:10 | Security controls | Connect each control to a real failure or attack. |
| 2:10–2:30 | Azure identity and storage | Explain Entra ID, RBAC, managed identity, and containers. |
| 2:30–3:00 | Preview and deployment | Run Bicep validation and explain `what-if`. |
| 3:00–3:30 | Live test | Upload the sample and check all outputs. |
| 3:30–3:45 | Duplicate test and monitoring | Upload the same bytes again and check evidence. |
| 3:45–4:00 | Review and cleanup | Quiz students and remove unnecessary resources. |

### Instructor demonstration rules

- Use fake data only.
- Do not display access tokens, system keys, or private configuration.
- Do not turn on Shared Key to make a demo easier.
- Stop if tests or Bicep validation fail.
- Review `what-if` before deployment.
- Keep the budget active.
- Clean up after the class.

---

## 36. Student exercises

### Exercise 1: Find the good and bad rows

Open `sample-data/mixed.csv` and predict which rows will be trusted. Run the pipeline and compare your prediction with the result.

### Exercise 2: Break a header safely

Copy the sample into a temporary file. Add two headers that normalize to the same name. Confirm that the pipeline rejects the collision.

Do not change the original sample file.

### Exercise 3: Add an unexpected column

Create a temporary CSV with a `secret_note` column. Confirm that exact-schema validation rejects the file.

### Exercise 4: Test a bad row

Create a temporary row with a bad date. Confirm that it goes to quarantine and does not appear in trusted Parquet.

### Exercise 5: Reconciliation

Read the audit summary and prove:

```text
input = trusted + quarantined
```

### Exercise 6: Exact duplicate

Upload the same sample bytes twice with different blob names. Explain why the second upload should not create another completed run.

### Exercise 7: Identity review

Use the Portal to find the Function's managed identity and its storage role assignments. Explain why a managed identity is safer than putting an account key in an app setting.

### Exercise 8: Cost review

Open the resource-group budget. Explain why a budget is a warning and not a guaranteed hard stop.

### Exercise 9: Threat-model update

Choose one remaining risk and propose:

- one preventive control;
- one detection control; and
- one test that proves the controls work.

---

## 37. Knowledge check

1. Why is a `.csv` extension not proof that a file is safe?
2. What is the difference between trusted storage and quarantine?
3. Why must quarantine still be protected?
4. What is a schema?
5. What is a header collision?
6. Why do we reconcile row counts?
7. What does SHA-256 identify in this lab?
8. What duplicate problem does SHA-256 not solve?
9. Why is local SQLite not used as Azure's shared state?
10. What does Event Grid do?
11. Why does Flex Consumption use the Event Grid blob source?
12. What is a managed identity?
13. Why is Shared Key disabled?
14. What does `--auth-mode login` mean?
15. What is Bicep `what-if` for?
16. Why should `infra/main.json` stay out of Git?
17. What should never appear in audit logs?
18. Does a $10 budget stop Azure from spending more than $10?
19. Does this lab prove HIPAA compliance?
20. What should you do after the live class ends?

---

## 38. Answer key

1. A name can lie; the file body and structure still need checks.
2. Trusted contains approved data; quarantine contains rejected data.
3. Rejected records may still contain private information.
4. The exact structure and types expected by the system.
5. Two different original headers becoming the same normalized header.
6. To detect silent row loss.
7. The exact bytes of one file.
8. The same business record placed in a different file with different bytes.
9. SQLite is local to one machine; Azure Functions can have several workers.
10. It sends the new-blob event to the Function.
11. Flex Consumption supports the event-based Blob trigger for this design.
12. An Azure-created identity that avoids a stored password.
13. To enforce Entra ID and RBAC instead of storage keys.
14. Use the signed-in Entra identity.
15. To preview planned Azure changes before deployment.
16. It is generated output; the reviewed Bicep file is the source.
17. Raw records, PHI, PII, passwords, tokens, keys, and other sensitive bodies.
18. No. It sends warnings; it is not a hard cap.
19. No. It is a synthetic non-production security lab.
20. Save safe evidence, review cost, and delete resources that are no longer needed.

---

## 39. Final checklist

### Local

- [ ] The project virtual environment is active.
- [ ] Python uses the project `.venv`.
- [ ] All 24 tests pass.
- [ ] Compilation passes.
- [ ] The sample produces 4 input, 2 trusted, and 2 quarantined rows.
- [ ] Generated outputs are ignored by Git.

### Azure

- [ ] The active subscription is correct.
- [ ] Required providers are registered.
- [ ] The resource group is development-only.
- [ ] The $10 warning budget exists.
- [ ] Bicep validation passes.
- [ ] The `what-if` preview contains only intended resources.
- [ ] The Function is indexed.
- [ ] Managed identity is enabled.
- [ ] Shared Key and anonymous blob access are disabled.
- [ ] The five storage containers exist.
- [ ] Event Grid subscription state is `Succeeded`.
- [ ] The synthetic file creates trusted, quarantine, and audit outputs.
- [ ] Audit math is 4 = 2 + 2.
- [ ] An exact duplicate does not create another completed run.
- [ ] Application Insights is connected.
- [ ] No secrets or private data were copied into Git or evidence.
- [ ] Unneeded resources were deleted after the lab.

---

## 40. Key takeaways

- Treat every incoming file as untrusted.
- Check the file, headers, schema, and rows before trusting data.
- Keep trusted, rejected, and audit data separate.
- Use a checksum plus one shared atomic claim to stop exact replay.
- Use managed identity and RBAC instead of storage keys.
- Preview Azure changes before deploying them.
- Keep logs useful but free of sensitive bodies.
- Tests, live evidence, monitoring, and cleanup are all part of engineering.

> The pipeline does not trust a file because it arrived. It trusts only the rows that proved they follow the rules.

---

## 41. Official references

- [Azure Functions Flex Consumption](https://learn.microsoft.com/azure/azure-functions/flex-consumption-plan)
- [Event-based Blob trigger tutorial](https://learn.microsoft.com/azure/azure-functions/functions-event-grid-blob-trigger)
- [Authorize Blob Storage with Microsoft Entra ID](https://learn.microsoft.com/azure/storage/blobs/authorize-access-azure-active-directory)
- [Assign an Azure role for Blob data](https://learn.microsoft.com/azure/storage/blobs/assign-azure-role-data-access)
- [Create and manage Azure budgets](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets)

---

## 42. Lab status

The reviewed Project 001 lab successfully demonstrated:

- 24 automated tests;
- Python 3.12 in GitHub and Azure;
- ADLS Gen2;
- Azure Functions Flex Consumption;
- Event Grid delivery;
- managed-identity storage access;
- two trusted rows written as partitioned Parquet;
- two rejected rows written to quarantine;
- privacy-safe audit evidence;
- exact duplicate protection;
- Application Insights integration; and
- cost alerts and teardown controls.

The validation used synthetic data in a non-production environment. It did not grant production authorization or compliance certification.

# Data 360 BYOC — Toolchain & Access Setup

Reference: [Code Extension in Data 360](https://developer.salesforce.com/docs/data/data-cloud-code-ext/guide/use-custom-code.html)
· [Set Up Salesforce CLI for Code Extension](https://developer.salesforce.com/docs/data/data-cloud-code-ext/guide/set-up-sdk.html)
· [Use a custom script](https://developer.salesforce.com/docs/data/data-cloud-code-ext/guide/use-custom-script.html)

Start here before building. Everything below is verified against two real customer
sandboxes (a partial-copy sandbox and a developer sandbox).

## 0. Local toolchain

| Component | Requirement | Known-good |
|---|---|---|
| Salesforce CLI | ≥ 2.130.9 | 2.146.3 |
| `@salesforce/plugin-data-code-extension` | ≥ 0.1.5 | 1.3.3 |
| `salesforce-data-customcode` (Python SDK) | **Python 3.11 only** | 6.1.0 |
| Python | **3.11** | 3.11.13 (`.venv`) |
| JDK | **17** | Temurin 17.0.16 |
| Docker | daemon running | 29.6.1 |
| `pipreqs` | required by `scan` | — |

- The SDK is **Python 3.11 only** and expects **JDK 17**. `artifacts.py`-style
  helpers that use PEP 701 f-strings need 3.12+ and will `SyntaxError`/`ImportError`
  under 3.11 — avoid importing them from the deploy path.
- Docker is used to build the dependency archive so wheels match Data 360's
  platform/arch; it is skipped when `requirements.txt` has no third-party packages.
- `pipreqs` derives `requirements.txt` from the entrypoint imports during `scan`;
  its absence fails with `PipreqsScanError`.
- The `sf` plugin shells out to the Python SDK, so both are needed regardless of
  which you drive.
- Local test runs (JDK 17 + Python 3.11):
  ```bash
  export JAVA_HOME="$(/usr/libexec/java_home -v 17)"
  PY="/path/to/.venv/bin/python"
  export PYSPARK_PYTHON="$PY" PYSPARK_DRIVER_PYTHON="$PY"
  "$PY" -m unittest discover -s tests -v
  ```
  Spark 3.5 on JDK 23 dies with `getSubject is supported only if a security
  manager is allowed` — pin JDK 17.

## 1. Toolchain workflow

```bash
cd code-extensions/<package>

# 1. Derive permissions + requirements from imports/DLO calls (DLO-to-DLO only;
#    for DMO-to-DMO author config.json by hand — scan is not authoritative)
sf data-code-extension script scan --entrypoint ./payload/entrypoint.py

# 2. Run locally against the sandbox's real data
sf data-code-extension script run --entrypoint ./payload/entrypoint.py

# 3. Build the deployment archive (Docker). Scrub __pycache__ first!
rm -rf ./payload/__pycache__
sf data-code-extension script zip --package-dir ./payload

# 4. Deploy (several minutes; server-side security scan runs)
sf data-code-extension script deploy \
  --name <ScriptName> --package-version 1.0.0 --description "<what it does>" \
  --package-dir ./payload --cpu-size CPU_L
```

Or drive the Python SDK directly (progress-reporting, same result):

```bash
datacustomcode deploy --path code-extensions/<package>/payload \
  --name <ScriptName> --version 1.0.0 --description "<what it does>" \
  --sf-cli-org "<alias>" --cpu-size CPU_L
```

`--path` must point at the directory holding `config.json` (`payload/`), **not**
the package root — the latter fails with `config.json not found`. The SDK looks
for `requirements.txt` in the **parent** of that path, which is why it lives at
the package root.

`--cpu-size`: `CPU_L`, `CPU_XL`, `CPU_2XL` (default), `CPU_4XL`; changeable later
on the Code Extension setup page, which moved to **Data Cloud Setup → Developer
Tools** in July 2026.
Older notes call it the Custom Code tab; see the README's "Conflicting guidance".

## 2. Constraints worth knowing up front

- A script reads DLOs and writes DLOs, **or** reads DMOs and writes DMOs — never
  a mix.
- The output object must live in the **same dataspace** as the input.
- Code Extension is **not supported in BYOK-enabled orgs**.
- **Once enabled, Code Extension cannot be disabled**, and running code consumes
  compute credits (product team).
  Agree this with the org owner before switching it on in a shared org.
- **Run-time limits:** a Script runs for at most 12 hours and a Function for at
  most 5 minutes (product team).
  Size heavy batch jobs so a full run fits well inside 12 hours.
- Scripts can read **Zero Copy** sources. Do not design for external callouts or streaming transforms until they ship.
- **DMO-to-DMO**: the output DMO is provisioned **by the transform** from the
  `config.json` schema — do not pre-create it (see the runbook §8).
- **DLO-to-DLO**: the output DLO must exist first; create it with the native
  `dataLakeFieldInputRepresentations` shape (runbook §8).
- Never commit org auth (`.sf/`, `.sfdx/`) or credentials.

## 3. REST / MCP access

BYOC provisioning is pure REST under `/services/data/vXX.0/ssot/`. The official
Connect REST API documentation for creating, deploying and running Code
Extensions now lives under **"Data Custom Code"**.
Check it before relying on the endpoints in this toolkit; the runbook §8 recipe
was worked out before those docs existed. Two access patterns, each via an
**External Client App** (Connected Apps can't be created as of Spring '26):

| App | Flow | Used by | Scopes |
|---|---|---|---|
| `Data_360_MCP` | Auth code + PKCE | Cursor via hosted Data 360 MCP | `MCP`, `RefreshToken` |
| `Data_360_Rest_API` | Client credentials | scripts / ad-hoc REST | `Api`, `RefreshToken`, `CDPQuery`, `SFApiPlatform`, `CDP` |

### Hosted MCP (Cursor)

`~/.cursor/mcp.json` — native `url` + `auth`, **not** `npx mcp-remote`:

```json
{
  "data360-<org>": {
    "auth": { "CLIENT_ID": "<consumer key of the ECA>" },
    "url": "https://api.salesforce.com/platform/mcp/v1/sandbox/data/data360"
  }
}
```

The `/sandbox/` segment distinguishes sandbox from production. Register all three
Cursor callback URLs on the ECA (port 8787 is fixed, can't be overridden from
`mcp.json`):

```
http://localhost:8787/callback
cursor://anysphere.cursor-mcp/oauth/callback
https://www.cursor.com/agents/mcp/oauth/callback
```

Before authorizing: log in to the target org in your default browser, log out of
other Salesforce orgs. See the Salesforce Hosted MCP Servers developer guide for
the full ECA settings and error table.

### Client-credentials REST (scripts / CI)

Credentials live in a gitignored `.env` as a `D360_<TAG>_*` block. For
`datacustomcode deploy`, env vars take precedence over the SDK's stale
`~/.datacustomcode/credentials.ini` (which defaults to refresh-token and fails
with `OAuth Tokens auth requires: refresh_token`):

```bash
set -a; . ./.env; set +a
export SFDC_LOGIN_URL="$D360_<TAG>_INSTANCE_URL"
export SFDC_CLIENT_ID="$D360_<TAG>_CLIENT_ID"
export SFDC_CLIENT_SECRET="$D360_<TAG>_CLIENT_SECRET"
export SFDC_AUTH_TYPE=client_credentials
```

Inspect state over REST reusing the CLI session:

```bash
sf api request rest "/services/data/v67.0/query/?q=SELECT+Name,Version,Status,DeploymentStatus+FROM+DataCustomCode+ORDER+BY+CreatedDate+DESC"
sf api request rest "/services/data/v67.0/ssot/data-model-objects"
sf api request rest "/services/data/v67.0/ssot/data-spaces"
```

The run-as user is the ceiling on reach — hold **`GenieAdmin`** (Data Cloud
Architect).

## 4. Verify the feature is provisioned

- `DataCustomCode` (label "Code Extension") and `MktDataTransform` are present and
  createable.
- `ssot/data-model-objects`, `ssot/data-lake-objects`, `ssot/data-spaces`,
  `ssot/query-sql` (POST) return 200.
- The dataspace you target exists (orgs often have many per-market dataspaces;
  `config.json` defaults to `"dataspace": "default"` — be explicit).

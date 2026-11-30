# Tooling and MCP setup

## Data 360 REST (primary)

`scripts/d360_client.py` uses OAuth client credentials against the org's External Client App.

1. ECA with scopes `api`, `cdp_api` (plus `sfap_api` for generations).
2. Enable client credentials in **both** `ExtlClntAppGlobalOauthSettings` and
   `ExtlClntAppOauthConfigurablePolicies` (`isClientCredentialsFlowEnabled=true`,
   `clientCredentialsFlowUser=<integration user>`). Use a dedicated least-privilege user in
   production.
3. `.env` next to the toolkit (never committed):

```bash
D360_<ORG>_INSTANCE_URL="https://<mydomain>.my.salesforce.com"
D360_<ORG>_CLIENT_ID="<consumer key>"
D360_<ORG>_CLIENT_SECRET="<consumer secret>"
```

## Data 360 MCP (local jar)

Useful for reads, SQL, retriever creation and search-index status. Do not use it to create
search indexes with prepend: `d360_search_index_create` drops decorators.

```bash
#!/usr/bin/env zsh
export DATA360_INSTANCE_URL="https://<mydomain>.my.salesforce.com"
export DATA360_CLIENT_ID="<consumer key>"
export DATA360_CLIENT_SECRET="<consumer secret>"
export DATA360_AUTH_FLOW="client_credentials"
export DATA360_LOGIN_URL="https://<mydomain>.my.salesforce.com"
export DATA360_API_VERSION="67.0"
exec java -jar ~/.data360-mcp-server/data360-mcp-server-1.0.0.jar
```

`chmod 700` the script and register it in `~/.cursor/mcp.json` as `{"command": "<script>", "args": []}`.
Tools follow `search → payload_examples → execute`.

## Salesforce CLI

Prompt templates and ECA policies: `sf project retrieve/deploy` with a metadata dir and
`package.xml` version 67.0. Confirm the target org first.

## AWS

`aws sso login --profile <profile>`; `boto3` in a venv for bulk copy/delete. Notifier Lambda
logs: `aws logs filter-log-events --log-group-name /aws/lambda/<notifier> --filter-pattern '"Beacon Response"'`.

## OCR / PDF tools (local inspection)

`brew install poppler tesseract`; German model: download `deu.traineddata` from
`tesseract-ocr/tessdata_best` into a local `TESSDATA_PREFIX`. Use for triage only, not as the
production text source.

# Data 360 Connect REST API spec

The official OpenAPI 3 spec of the Data 360 (Data Cloud) Connect REST API (`/services/data/vXX/ssot/...`),
kept here so agents and people can look up endpoints, parameters and request bodies offline.

| File | What it is |
|---|---|
| `cdp-connect-api-Swagger.yaml` | The spec, byte-for-byte as published at <https://developer.salesforce.com/static/datacloud/connectapi/spec/cdp-connect-api-Swagger.yaml> |
| `ENDPOINTS.md` | Generated index: every operation (method, path, summary) grouped by area. Search this first. |
| `spec-meta.json` | API version, publish date (`Last-Modified`), SHA-256, size and when it was fetched |
| `refresh_spec.py` | Downloads the latest spec, reports added, removed and newly deprecated operations, rebuilds the index |
| `rules/data360-connect-api-spec.mdc` | Cursor rule: refresh the spec whenever the Connect API comes up. Installed in `~/.cursor/rules/`. |

Docs page (three-panel reference): <https://developer.salesforce.com/docs/data/connectapi/references/spec>

## Refresh

```bash
cd <path-to-repo>/data360-reference/connect-api
python3 refresh_spec.py          # prints "Unchanged" or the list of changed operations
python3 refresh_spec.py --index  # rebuild ENDPOINTS.md only
```

Needs `pip install playwright pyyaml` and `playwright install chromium`. The spec URL answers 404 to
curl and Python HTTP clients, so the script fetches it with the browser's `fetch()` from a
developer.salesforce.com page, which returns the original bytes. A plain Playwright page navigation
works too, but re-encodes the text (’ becomes â€™), so don't use that.

After a refresh that changed something, commit the three generated files in this folder.

## Looking things up

- Find the endpoint: `grep -n "access-policies" ENDPOINTS.md`.
- Request body: in the YAML, find the path, read `requestBody` → `$ref`, then the schema under
  `components/schemas/<Name>`. With Python:
  `yaml.safe_load(open('cdp-connect-api-Swagger.yaml'))['components']['schemas']['AccessPolicyInputRepresentation']`.
- Fields carry `**Available Version:** NN.0` in their descriptions; call the API with at least that version.

## The org accepts it, the spec does not list it

`POST /ssot/machine-learning/model-setups` is not in the v68.0 spec fetched 2026-11-25, and so not in
`ENDPOINTS.md`, but it creates an Einstein Studio model container (sandbox, 2026-11-25). Setup-version create
and prediction-job create are in the spec. Authoring steps: `../../data360-devops-toolkit/runbook/predictive-models.md`.

## Spec says it exists, the org says NOT_FOUND

The spec lists everything that's GA. An org can still answer `NOT_FOUND` when the feature is gated
or not yet rolled out there. Example (Oct 2026): `/ssot/data-governance/access-policies` (create,
read, update and delete Data 360 access policies, from v67.0) returned `NOT_FOUND` in a customer
sandbox and production; it needs enabling by the governance team .

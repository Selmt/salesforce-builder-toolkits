# Data 360 reference

Offline reference material for Data 360 (Data Cloud): the standard data model and the Connect REST
API. Use it when designing a data model or looking up an `/ssot/` endpoint without a live org.

| Path | What it is |
|---|---|
| [`ssot-dmo-catalog.md`](ssot-dmo-catalog.md) | Standard SSOT DMOs: naming patterns (`ssot__<Name>__dlm`, `<Name>_std__dlm`), API names and categories checked against a live org, useful standard DMOs missing from the doc page, and how to page through the full DMO list. Check it before creating a custom DMO. |
| [`connect-api/`](connect-api/README.md) | The Data 360 Connect REST API OpenAPI spec and tooling around it (below). |
| [`AGENT_INSTRUCTIONS.md`](AGENT_INSTRUCTIONS.md) | Hard rules and order of work to give an AI agent looking up endpoints or DMOs. |

## `connect-api/`

| File | What it is |
|---|---|
| `cdp-connect-api-Swagger.yaml` | The official spec, byte-for-byte as published on developer.salesforce.com. Vendor file; don't edit it. |
| `ENDPOINTS.md` | Generated index of every operation (method, path, summary) grouped by area. Search this first. |
| `spec-meta.json` | API version, publish date, SHA-256, size and fetch time of the current spec. |
| `refresh_spec.py` | Downloads the latest spec, reports added, removed and newly deprecated operations, and rebuilds `ENDPOINTS.md`. Needs `playwright` and `pyyaml`. |
| `rules/data360-connect-api-spec.mdc` | Cursor rule that tells the agent to refresh the spec and look up endpoints whenever the Connect API comes up. |

See [`connect-api/README.md`](connect-api/README.md) for refresh and lookup instructions.

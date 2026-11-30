# Data 360 semantic layer toolkit

Building, extending, repairing and verifying Data 360 semantic data models (SDMs) through the Connect REST API:
data objects with controlled field names, relationships, fan-out and fact-tree rules, logical views, the
calculated-field formula grammar (what the parser accepts and rejects), semantic metrics that the Tableau Next UI
can open, locks and inheritance on app-managed models, semantic queries and reconciliation against SQL, and
AI-readiness for agents. Learned on live builds between June and October 2026 in service, sales, customer-360 and
adoption-scorecard models.

Related toolkits:

- `../tableau-next-toolkit/`: dashboards and visualizations on top of these models.
- `../data360-semantic-enrichments-toolkit/`: **semantic enrichments** (business-rule statements on Data 360
  objects for the Data Q&A agent). That is a different feature from the model's own descriptions and
  `businessPreferences`, which are covered here.
- `../data360-hosted-mcp-toolkit/`: connecting Cursor to the Salesforce-hosted Data 360 MCP server.

## Contents

| Path | What it is |
|---|---|
| `AGENT_INSTRUCTIONS.md` | Hard rules and order of work to give an AI agent |
| `GOTCHAS.md` | Every error met so far, grouped by models, relationships, formulas, metrics, AI-readiness, queries, locks |
| `runbook/models-and-relationships.md` | Endpoints, anchor-then-incremental create, controlled field names, relationship rules, fact trees, cycles, fan-out, logical views, reading a model back |
| `runbook/calculated-fields.md` | Payloads, `aggregationType` / `level` pairing, reference syntax, grammar table (accepted vs rejected), nulls and blanks, patterns (KPI split, era scope, dated currency conversion), FIXED LOD scope |
| `runbook/metrics.md` | Metric body, time anchor, identifying dimension, superset rule, insight types, filters, full-PUT updates |
| `runbook/locks-and-inheritance.md` | `EDIT_LOCKED` vs `DATA_KIT_LOCKED` vs `SemanticModelLock`, inheritance and propagation, repairing dashboards after an app model changed, updating without wiping |
| `runbook/querying.md` | Semantic query gateway and MCP query shapes, `tableField` vs `semanticField`, query limits that look like bugs, the verification method |
| `runbook/ai-readiness.md` | `agentEnabled`, `businessPreferences` template, descriptions, the split 255-character limit, labels and values |
| `runbook/moving-models.md` | Copying a model between orgs over REST: write order, turning a GET into POST bodies, what cannot be copied (bins, field overrides), the full endpoint matrix (parameters, groupings, hierarchies, model filters, views, clone), member bodies, verification |
| `runbook/mcp-and-api-surfaces.md` | Which REST and MCP surfaces have SDM tools, the MCP bugs and workarounds, setup friction |
| `scripts/sdm_rest.py` | Export, get, post, merge-put (safe full replacement), patch-model, validate, query, description length check |
| `templates/` | Placeholder payloads for every write, both query shapes, a logical view, and the `businessPreferences` text |
| `examples/sales-order-model/` | Worked example: idempotent build of a sales model with dated currency conversion, metrics and a verification plan |

## Quick start

```bash
ORG=<alias from .sf/config.json>
cd scripts

python3 sdm_rest.py -o "$ORG" export My_SDM                       # restore point
python3 sdm_rest.py -o "$ORG" post My_SDM/calculated-measurements ../templates/calculated_measurement.json
python3 sdm_rest.py -o "$ORG" post My_SDM/metrics ../templates/metric.json
python3 sdm_rest.py -o "$ORG" merge-put My_SDM/metrics/My_Metric_mtc '{"description": "Net sales by billing date"}'
python3 sdm_rest.py -o "$ORG" validate My_SDM
python3 sdm_rest.py -o "$ORG" query ../templates/semantic_query_gateway.json
```

## Conflicting guidance resolved

Sources disagreed on several points. Each runbook ends with a "Conflicting guidance" table; the main decisions:

| Topic | Recommendation | Where |
|---|---|---|
| Metric update | GET, modify, full `PUT` (PATCH returns 405; a partial PUT silently empties `additionalDimensions`) | `runbook/metrics.md` |
| Metric field names | `measurementReference.calculatedFieldApiName` (calculated measure) or `measurementReference.tableFieldReference` (base measure, Jun 2026), and `timeDimensionReference.tableFieldReference` | `runbook/metrics.md` |
| 255-character description limit | Raw length for the model description, which may also be silently truncated (Jul 2026); double-HTML-encoded length for calculated-field and metric descriptions; field descriptions above 255 fail with `DataTruncated` | `runbook/ai-readiness.md` |
| MCP write tools | The hosted Data 360 MCP now lists `d360_sdm_*` write tools (Oct 2026); test any MCP write tool on a copy, because earlier ones replaced whole models | `runbook/mcp-and-api-surfaces.md` |
| Moving models between orgs | No native `SemanticModel` Metadata API type. Data Kits are the product route (Sep 2026) but drop model filters; a REST rebuild member by member is proven and verifiable (2026-10-24). Models cannot be deployed into Companion orgs | `runbook/moving-models.md` |
| Model `PUT` | Never with a partial body: it returns 200 and deletes every member. Even a complete body (the IDE extension's Deploy) deletes every hierarchy and model filter (2026-10-24). `PATCH` the model, `PUT` single members | `runbook/moving-models.md` |
| Nulls and distinct counts | `ISNULL()` (+ `= ''` for text) and `COUNTD()`; never SQL `IS NULL` or `COUNT(DISTINCT)` | `runbook/calculated-fields.md` |
| Model-level update | REST PATCH with model fields only; the MCP update tool replaces the whole model | `runbook/locks-and-inheritance.md` |
| Logical views | Authorable over REST by cloning an existing view's shape, though undocumented; `PATCH` / `PUT` gets around the UI's 9-field limit (Aug 2026) | `runbook/models-and-relationships.md` |
| Query endpoint and grouping | `/semantic-engine/gateway` with `grouping: "ROW_GROUPING"`; `rowGrouping: true` only on the MCP tool | `runbook/querying.md` |

## Requirements

- `sf` CLI authenticated to the org with Data 360 access; Python 3 (standard library only).
- Optional: the org's self-hosted Data 360 MCP server for `payload_examples`, reads, `validate` and SQL.

## Credits

Endpoint and payload mechanics build on the Tableau skills (`tableau-semantic-authoring`, especially `references/sdm-creation-api.md`, `references/sdm-ai-readiness-api.md`
and `references/metric-design.md`). This toolkit adds what live builds showed on top of it.

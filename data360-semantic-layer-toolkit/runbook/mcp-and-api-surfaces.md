# MCP servers and API surfaces for the semantic layer

Which surface can do what, the bugs in the MCP tools, and the workaround for each. Status as of the dates given;
re-check `search` on your MCP server before assuming a gap still exists.

## 1. Surfaces at a glance

| Surface | SDM read | SDM write | Semantic query | Notes |
|---|---|---|---|---|
| Data 360 Connect REST (`/ssot/semantic/...`) | yes | yes, everything | gateway `/semantic-engine/gateway` | The reliable path. Use `sf api request rest` or curl with the CLI token. |
| Self-hosted Data 360 MCP server (`d360_sdm_*` family) | yes | partly (bugs below) | `d360_sdm_query` | One server per org, OAuth client credentials. |
| Salesforce-hosted Headless 360 / Data 360 MCP (`api.salesforce.com/platform/mcp/v1/data/data360`) | yes, `d360_sdm_*` family listed (Oct 2026) | listed: tools that create models and relationships, for example `d360_sdm_create` | check `search` | Changed (Oct 2026): the hosted catalog now lists `d360_sdm_*` tools that can create models and relationships; `d360_sdm_create` is in the Data 360 MCP tools doc. Write behaviour not yet tested by this toolkit; see section 5. Other families: DataStreams, CalculatedInsight, DataLakeObject, DataModelObject, DataModelObjectMapping, SemanticSearch, DataTransform, Connection, Query. Setup: `../../data360-hosted-mcp-toolkit/`. |
| Tableau Next MCP server (separate from the Data 360 servers) | check its tool list | `update_semantic_model`, which calls `patchSemanticModel` (Sep 2026) | check its tool list | New. A patch-based update should merge, but test it on a copy of the model first (section 5). |
| Tableau Next REST (`/tableau/...`) | no | no | no | Dashboards and visualizations only; see `../../tableau-next-toolkit/`. |
| Metadata API | no | no | no | `SemanticModel` is not a deployable type and there is still no native `SemanticModel` Metadata API type; semantic models are packaged through Data Kits (Sep 2026). Semantic models cannot be deployed into Companion orgs; share them from the Home org (Oct 2026). Script one-org builds against REST. Org-to-org copies can also be rebuilt over REST, member by member, and verified (2026-10-24): `moving-models.md`. |
| Vendor scripts (Tableau skills) | yes | yes | yes | `create_sdm.py`, `add_data_object.py`, `add_relationship.py`, `create_calc_field.py`, `create_metric.py`, `update_*.py`, `discover_sdm.py`; they wrap the REST calls above. |

## 2. Self-hosted MCP: what worked

- `search` (intent to tool family) and `payload_examples` (request shapes) work **without** touching the target
  org, so you can plan writes against documentation only. Call `payload_examples` with
  `{"tool_name": "<tool>"}`; useful tools for SDM shapes: `d360_sdm_data_object_create`,
  `d360_sdm_relationship_create`, `d360_sdm_calc_dim_create`, `d360_sdm_calc_measure_create`,
  `d360_sdm_metric_create`, `d360_sdm_query`. The examples can disagree with what the REST API accepts (the
  relationship example shows `criteria` as an array the tool itself cannot send); the runbooks win.
- Reads: `d360_sdm_list`, `d360_sdm_get`, `d360_sdm_data_objects_list`, `d360_sdm_dimensions_list`,
  `d360_sdm_measurements_list`, `d360_sdm_relationships_list`, `d360_sdm_dependencies`.
- `d360_sdm_validate`, `d360_sdm_formula_metadata`.
- `d360_sdm_relationship_delete`.
- `d360_sdm_query`, once the query is passed as a string (`querying.md` section 3).
- Calculated dimension and measure creates (`d360_sdm_calc_dim_create`, `d360_sdm_calc_measure_create`) worked,
  but REST gives more control.

## 3. Self-hosted MCP: bugs and workarounds

| Tool | Symptom | Cause | Workaround | Seen |
|---|---|---|---|---|
| `d360_sdm_relationship_update` | `405 METHOD_NOT_ALLOWED (Allowed are DELETE, GET, HEAD, PUT)` | The tool sends PATCH; the resource supports PUT (full replace) and DELETE only. | REST `PUT .../relationships/{name}` with the full body. | July 2026 |
| `d360_sdm_relationship_create` | Native array: schema rejects it. Stringified array: read as one object. Stringified object: `JSON_PARSER_ERROR: unexpected array`. Later build: `Cannot deserialize value of type java.lang.String from Array value ... SdmRelationshipCreateRequest["criteria"]` | `criteria` typed as String in the tool, array on the API; `payload_examples` shows an array. | REST `POST .../relationships` with `criteria` as a native array. | July 2026, reconfirmed |
| `d360_sdm_query` | `Cannot deserialize value of type java.lang.String from Object value ... SdmSemanticQueryRequest["structuredSemanticQuery"]` | Same class of bug. | Pass the query as a JSON-encoded string, or use the REST gateway. | July 2026 |
| `d360_sdm_metric_create` | Body rejected (missing `measurementReference`) | Same family; the metric definition is also typed as a string. | REST `POST .../metrics`. | July 2026 |
| `d360_sdm_update` | Model-level change wiped every child object | Full replace, not merge. | REST `PATCH /ssot/semantic/models/{model}` with model fields only. | August 2026 |
| (none) | No logical-view tools | Not implemented. | REST `.../logical-views`. | July 2026 |
| relationship writes | `Required fields are missing: [MasterLabel]` | `label` omitted (backs `MasterLabel`). | Always send `label`. | conditional |

## 4. Self-hosted MCP: setup friction

- **One server per org**: a wrapper script and an External Client App per org, each a separate `mcp.json` entry.
  `payload_examples` from another org's server is fine for shapes (it is documentation only).
- `400 invalid_grant: no client credentials user enabled`: the External Client App's client credentials flow has no
  **Run As** user. Setup → External Client App Manager → the app → Policies → OAuth Policies → Client Credentials
  Flow → Run As: an integration user with Data 360 access and the `cdp_api`, `cdp_query_api` and `api` scopes. Wait
  a couple of minutes.

## 5. Hosted MCP: friction

- The hosted catalog now lists `d360_sdm_*` tools, including tools that create models and relationships (
  Oct 2026).
  This toolkit has not tested their writes. Earlier MCP update tools replaced whole models (`d360_sdm_update`,
  section 3), so check how each write tool behaves on a copy of the model before using it on a real one, and
  export the model first. REST stays the reference path.
- `search` rejected its documented `limit` parameter: `JSON_PARSER_ERROR: Unrecognized field "limit"`. Omit it.
- The hosted OAuth server does not support dynamic client registration; configure a client id explicitly. Exact
  callback URL matching applies. Details for Cursor: `../../data360-hosted-mcp-toolkit/`.

## 6. Practical split

| Operation | Use |
|---|---|
| Discover shapes before a write | `payload_examples` on any Data 360 MCP server |
| Read a model, list fields, dependencies | MCP reads or REST GET |
| Create or change objects, fields, relationships, metrics, logical views | REST |
| Model-level settings (`agentEnabled`, `businessPreferences`) | REST PATCH |
| Validate | MCP `d360_sdm_validate` or REST `POST .../validate` |
| Query for verification | REST gateway, or `d360_sdm_query` with a string query |
| SQL ground truth | `d360_query_sql` or REST `/ssot/query` |
| Model writes through any MCP tool (hosted `d360_sdm_*`, Tableau Next `update_semantic_model`) | Only after testing the tool on a copy of the model and taking an export |

## Conflicting guidance

| Topic | Current | Superseded | Source |
|---|---|---|---|
| SDM tools on the hosted Data 360 MCP | The hosted Headless 360 / Data 360 MCP catalog lists `d360_sdm_*` tools that can create models and relationships (Oct 2026). | "Salesforce-hosted Data 360 MCP: no SDM family (July 2026)" and "No SDM tools. Keep the self-hosted server or REST for semantic work." | |

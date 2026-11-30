# Templates

Placeholder payloads for the Data 360 semantic layer. All paths are under `/services/data/v66.0` and take no
`minorVersion`. Replace every `{{PLACEHOLDER}}`; field references are semantic apiNames exactly as stored in the
model, never source column names (except `dataObjectFieldName`, which is the source column). Keys starting with
`_note` are comments: delete them before sending.

| File | Method and path |
|---|---|
| `sdm_create_anchor.json` | `POST /ssot/semantic/models` (one object only) |
| `data_object_add.json` | `POST /ssot/semantic/models/{model}/data-objects` |
| `base_dimension.json` | `POST .../data-objects/{object}/dimensions` |
| `base_measure.json` | `POST .../data-objects/{object}/measurements` |
| `relationship.json` | `POST .../relationships`, or `PUT .../relationships/{name}` with the same full body |
| `calculated_measurement.json` | `POST .../calculated-measurements` |
| `calculated_dimension.json` | `POST .../calculated-dimensions` |
| `metric.json` | `POST .../metrics`; for updates GET, change, `PUT .../metrics/{name}` with the full body |
| `metric_with_filter.json` | same, scoped with `filters` + `filterLogic` (filter field mirrored into `additionalDimensions`) |
| `model_ai_readiness_patch.json` | `PATCH /ssot/semantic/models/{model}` |
| `model_settings_patch.json` | `PATCH /ssot/semantic/models/{model}` (`Exception` or `Union`) |
| `business_preferences.txt` | text for the `businessPreferences` field |
| `semantic_query_gateway.json` | `POST /semantic-engine/gateway` |
| `mcp_sdm_query.json` | arguments for `d360_sdm_query` on the self-hosted MCP server |
| `logical_view.json` | `POST .../logical-views` (undocumented shape; clone from an existing view) |
| `logical_view_custom_sql.json` | `POST .../logical-views` for a custom-SQL view (proven on a production org, 2026-11-03) |

Check the formula in `calculated_measurement.json`: an expression with an aggregate needs `UserAgg` and
`AggregateFunction`; a row-level expression needs an explicit aggregation and `Row`.

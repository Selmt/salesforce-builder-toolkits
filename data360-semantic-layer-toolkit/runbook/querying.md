# Querying and verifying a semantic model

How to query a model through the semantic engine, how to check every number against SQL on the raw data, and the
query limits that look like data bugs but are not.

## 1. Surfaces

| Surface | Path | Use |
|---|---|---|
| Semantic query gateway (REST) | `POST /services/data/v66.0/semantic-engine/gateway` | Proven path for semantic queries (June to August 2026). Returns 201 with `status: "SUCCESS"`. |
| `d360_sdm_query` (self-hosted Data 360 MCP server) | MCP `execute` | Works, with a different body shape (section 3). |
| Data 360 SQL, synchronous | `POST /services/data/v64.0/ssot/query` with `{"sql": "..."}` | Ground truth on DLOs and DMOs; returns `{data, metadata, rowCount}`. |
| Data 360 SQL, asynchronous | `POST /services/data/v66.0/ssot/query-sql`, then `GET .../{queryId}` and `.../{queryId}/rows` | Large results. |
| `d360_query_sql` (MCP) | MCP `execute` | Same SQL, simpler auth. |

## 2. Gateway body

```json
{
  "semanticModelApiName": "Sales_SDM",
  "structuredSemanticQuery": {
    "fields": [
      {"expression": {"tableField": {"name": "Account_Region", "tableName": "Account"}},
       "alias": "region", "grouping": "ROW_GROUPING"},
      {"expression": {"semanticField": {"name": "Net_Sales_clc"}}, "alias": "net_sales"},
      {"expression": {"tableField": {"name": "Net_Amount", "tableName": "Sales_Order"}},
       "alias": "raw_sum", "semanticAggregationMethod": "SEMANTIC_AGGREGATION_METHOD_SUM"}
    ],
    "options": {
      "limitOptions": {"limit": 50},
      "sortOrders": [{"simpleSortOrder": {"sortByFieldAlias": "net_sales", "sortingOrder": "DESC"}}]
    }
  }
}
```

- **Physical fields**: `tableField {name, tableName}`. The key is `tableName`, not `table`; `tableName` is the SDM
  object apiName and `name` is the stored (possibly suffixed) field apiName.
- **Existing calculated fields**: `semanticField {name}` with **no** `tableName`. `calculatedField {name}` is for
  an inline formula and fails on an existing field's name with `INVALID_API_INPUT ... Expression cannot be null or
  empty`.
- **Dimensions to group by** need `"grouping": "ROW_GROUPING"`.
- **Raw measures** take `semanticAggregationMethod` (`SEMANTIC_AGGREGATION_METHOD_SUM`, `_AVG`, `_COUNT`, `_MIN`,
  `_MAX`, `_USER_AGG`), not `aggregateFunction`.
- **Sort** with `sortingOrder: "ASC" | "DESC"`, not `SORTING_ORDER_ASCENDING`.
- Some callers address the model by `semanticModelId` plus `dataspace: "default"` instead of the apiName; both
  were used successfully.
- Response rows: `queryResults.queryData.rows[].values[]`, in field order.

Template: `templates/semantic_query_gateway.json`.

**Filters** (found by probing a production org, Oct 2026; not in the published field reference): `filter` is a `Predicate`
holding a `binaryPredicate` with `leftExpression`, `binaryOperator` and `rightExpression`; the equality value is
`BINARY_OPERATOR_EQUALS`. Keys such as `logicalOperator`, `comparison`, `left`/`right` and `operator` are rejected.

```json
"filter": {"binaryPredicate": {
  "leftExpression": {"tableField": {"name": "Sales_Country", "tableName": "Sales"}},
  "binaryOperator": "BINARY_OPERATOR_EQUALS",
  "rightExpression": {"stringExpression": "GB"}}}
```

No AND / OR predicate key was found. Several conditions work as one inline formula compared with `true`:

```json
"filter": {"binaryPredicate": {
  "leftExpression": {"calculatedField": {"expression": "[Sales].[Sales_Country] = 'GB' AND [Sales].[Brand] = 'BrandA'"}},
  "binaryOperator": "BINARY_OPERATOR_EQUALS",
  "rightExpression": {"boolExpression": true}}}
```

## 3. `d360_sdm_query` (MCP) body

The self-hosted MCP tool takes the query as a **JSON-encoded string**, and marks group-by dimensions with
`"rowGrouping": true`:

```json
{
  "modelApiNameOrId": "Sales_SDM",
  "structuredSemanticQuery": "{\"fields\":[{\"rowGrouping\":true,\"expression\":{\"semanticField\":{\"name\":\"Region_clc\"}},\"alias\":\"Region\"},{\"expression\":{\"semanticField\":{\"name\":\"Net_Sales_clc\"}},\"alias\":\"Net_Sales\"}]}"
}
```

- Passing the query as an object fails with
  `Cannot deserialize value of type java.lang.String from Object value ... SdmSemanticQueryRequest["structuredSemanticQuery"]`.
- **A group-by that returns one row with the dimension column missing** means the dimension was silently dropped:
  `rowGrouping: true` was forgotten. It is not a join or data problem.

Template: `templates/mcp_sdm_query.json`.

### Debugging a formula without creating a field

The gateway accepts an inline formula as `{"expression": {"calculatedField": {"expression": "<formula>"}}}`. It is
evaluated as a **row-level dimension**: an aggregate inside it fails with
`Semantic calculated dimension can only be Row level or LOD level. Error code: CALC_DIMENSION_LEVEL_ERROR`. Group
by it next to an existing count measure to see what the formula returns per row (production, 2026-10-25):

```json
{"semanticModelApiName": "My_SDM",
 "structuredSemanticQuery": {"fields": [
   {"expression": {"calculatedField": {"expression": "IF [Step].[Name] = 'create_event' THEN MID([Step].[Output], FIND([Step].[Output], 'StartDateTime'), 40) END"}},
    "alias": "probe", "grouping": "ROW_GROUPING"},
   {"expression": {"semanticField": {"name": "Event_Count_clc"}}, "alias": "n"}],
  "options": {"limitOptions": {"limit": 5}}}}
```

A probe that returns one `NULL` group holding the whole count means the formula never matched. Fix it here, then
write the field.

## 4. Limits that look like bugs

| Symptom | Meaning | What to do |
|---|---|---|
| `USER_ILLEGAL_ARGUMENT_RELATIONSHIP_NO_PATH_ERROR` when combining measures from several spokes in one query | The fields have no single join path. Query composition limit, not missing data. | Query one spoke (or one measure) at a time. On a dashboard each card is its own query, so it renders. |
| A cross-object query throws although both objects have data | `queryUnrelatedDataObjects: "Exception"` and no join path between them. | Add the relationship, or query separately. |
| `Expression across multiple fact trees is not supported` | A measure spans disconnected parts of the graph. | Re-point the measure or restore the relationship. |
| A metric query cannot be sliced by a dimension | `structuredMetricQuery` on v66.0 has no group-by field (`groupBys`, `dimensions`, `fields`, `groupingFields`, `additionalGroupings` were all rejected). It returns the headline per time grain only. | Slice the underlying calculated measure with `structuredSemanticQuery`. |
| A calculated measure returns `null` where 0 was expected | No rows matched (for example no feedback events on a channel). | Correct if the data is empty; use `IFNULL` only if 0 is the honest answer. |
| An "average" field is null for a whole feature | The source never populates the field for that feature (for example background generations log no accept/edit action). | Data design, not a formula bug; document it as a caveat. |

## 5. Verification method

Do this after every batch of writes, before a dashboard or agent uses the model. Keep batches small (5 to 10
artifacts) so a failure points at a few candidates, and try new patterns on a copy of the model before the real
one. When a write misbehaves, rerun it with `sf api request rest ... --include` (`-i`) to see the HTTP status and
headers next to the body.

1. **Ground truth in SQL** on the raw DLO or DMO for each measure (`COUNT(DISTINCT ...)` is fine in plain SQL).
2. **Grand totals through the semantic layer**: all measures in one ungrouped query; every value matches SQL.
3. **By dimension**: group by each main dimension; additive measures must sum back to the grand total, and the
   buckets of each calculated dimension must sum to the population.
4. **Fan-out check**: compare row count and sum, ungrouped versus grouped by a field across each join
   (`models-and-relationships.md` section 6).
5. **Self-checks**: complementary measures add up (score + gap to target = maximum), percentage measures are in
   the expected range, the "with" and "without" sides add up to the total.
6. **Spot-check the agent**: ask the questions users will ask, including the traps written into
   `businessPreferences`.

Keep the verification queries in files next to the build script so they can be replayed after every change.

## Conflicting guidance

| Topic | Recommended | Other guidance | When the other side applies |
|---|---|---|---|
| REST query endpoint | `POST /semantic-engine/gateway` (vendor-verified June 2026, used live August 2026). | One July 2026 note pointed at `POST /ssot/semantic/query`; generic `/ssot/semantic/...` query paths returned 404. | Not observed working. |
| Grouping flag | `"grouping": "ROW_GROUPING"` on the REST gateway. | `"rowGrouping": true` on `d360_sdm_query`. | Each on its own surface; they are not interchangeable. |
| Query argument type | Native JSON object on the REST gateway. | JSON-encoded string on `d360_sdm_query`. | Same: depends on the surface. |

# Semantic metrics

A metric (`_mtc`) wraps one calculated measure with a time dimension, breakdown dimensions and insight settings.
Tableau Next metric widgets and Tableau Next insights bind to metrics, not to measures.

## 1. Endpoints

| Operation | Method and path |
|---|---|
| List | `GET /ssot/semantic/models/{model}/metrics` (envelope `{"metrics": [...]}`) |
| Create | `POST .../metrics` |
| Read one | `GET .../metrics/{apiName}` |
| Update | `GET`, change, strip read-only fields, `PUT .../metrics/{apiName}` with the **complete** body |
| Delete | `DELETE .../metrics/{apiName}` |

## 2. Create body

```json
{
  "apiName": "Net_Sales_mtc",
  "label": "Net Sales",
  "description": "Invoiced net sales in the corporate currency by billing date.",
  "aggregationType": "UserAgg",
  "measurementReference": {"calculatedFieldApiName": "Net_Sales_clc"},
  "timeDimensionReference": {"tableFieldReference": {"tableApiName": "Sales_Order", "fieldApiName": "Billing_Date"}},
  "timeGrains": ["Day", "Week", "Month", "Quarter", "Year"],
  "additionalDimensions": [
    {"tableFieldReference": {"tableApiName": "Account", "fieldApiName": "Account_Region"}},
    {"tableFieldReference": {"tableApiName": "Sales_Order", "fieldApiName": "Channel"}}
  ],
  "insightsSettings": {
    "identifyingDimension": {
      "identifierDimensionReference": {"tableFieldReference": {"tableApiName": "Account", "fieldApiName": "Account_Region"}}
    },
    "insightsDimensionsReferences": [
      {"tableFieldReference": {"tableApiName": "Account", "fieldApiName": "Account_Region"}},
      {"tableFieldReference": {"tableApiName": "Sales_Order", "fieldApiName": "Channel"}}
    ],
    "insightTypes": [
      {"type": "TopContributors", "enabled": true},
      {"type": "BottomContributors", "enabled": true},
      {"type": "ConcentratedContributionAlert", "enabled": true},
      {"type": "TopDrivers", "enabled": true},
      {"type": "TopDetractors", "enabled": true},
      {"type": "CurrentTrend", "enabled": true},
      {"type": "TrendChangeAlert", "enabled": true},
      {"type": "ComparisonToExpectedRangeAlert", "enabled": false}
    ],
    "singularNoun": "",
    "pluralNoun": "",
    "sentiment": "SentimentTypeUpIsGood"
  },
  "filters": [],
  "isCumulative": false,
  "isGoalEditingBlocked": false
}
```

Full template with placeholders: `templates/metric.json`; scoped variant: `templates/metric_with_filter.json`.

A **calculated dimension** as a breakdown or identifying dimension is referenced as
`{"calculatedFieldApiName": "Region_clc"}` in place of the `tableFieldReference` object, in
`additionalDimensions`, `insightsDimensionsReferences` and `identifyingDimension.identifierDimensionReference`
alike (seen in the Employee Agent Analytics app metrics and used live, production, 2026-10-25). A field inside a
logical view uses `tableFieldReference` with the view's apiName as `tableApiName`.

## 3. Rules

1. **Point `measurementReference` at an existing measure.** `measurementReference.calculatedFieldApiName` points at
   a calculated measure, which must exist first; otherwise `measurementReference.calculatedFieldApiName not found`.
   For a base measure, `measurementReference.tableFieldReference` (`{tableApiName, fieldApiName}`) is also valid: an
   engineer's `v67.0` metric POST example from June 2026 uses it (Jun 2026).
   This toolkit's builds used only `calculatedFieldApiName`.
2. **Every metric needs a time dimension**, even for measures with no natural date. Pick a **business event
   date** on the measure's own fact (billing date, case created date, session start, submission date). Never a
   plumbing column: `cdp_sys_*` (for example `cdp_sys_PartitionDate`), `*_SourceVersion`, `KQ_*`, load or ingest
   timestamps, `DataSource__c`. A plumbing anchor gives a metric that renders and tracks the data pipeline
   instead of the business.
3. **`tableFieldReference` holds the SDM object apiName and the field apiName exactly as stored.** In models
   whose fields were auto-bound with object prefixes the field looks like `Case_CreatedDate`; that is just the
   stored name, not a concatenation rule.
4. **`identifyingDimension` is mandatory in practice.** The Tableau Next metric UI dereferences
   `insightsSettings.identifyingDimension.identifierDimensionReference` on load and crashes with
   `Cannot read property 'identifierDimensionReference' of undefined` when it is missing or flat. Reference
   metrics in an org are not a safe template: several had none.
5. **Superset rule.** Every field used by `identifyingDimension`, `insightsDimensionsReferences[]` or
   `filters[].fieldName` must also be in top-level `additionalDimensions[]`:
   - an insight or identifying dimension missing from it fails at create with
     `Validation Failed: ... Insight dimension (<Table>.<Field>) is missing from the metric additional dimensions.`;
   - a filter field missing from it **succeeds at create** and leaves the metric unqueryable:
     `Metric Definition Filter Field <Field> is not found in Metric Definition.`
6. **`insightTypes` is an array of `{type, enabled}` objects.** A list of strings is accepted and then no
   insights appear. Types seen in live metrics: `TopContributors`, `BottomContributors`,
   `ConcentratedContributionAlert`, `TopDrivers`, `TopDetractors`, `CurrentTrend`, `TrendChangeAlert`,
   `ComparisonToExpectedRangeAlert`, `OutlierDetection`, `RecordLevelTable`.
7. **Sentiment.** `SentimentTypeUpIsGood` (default), `SentimentTypeUpIsBad` (discount, returns, at-risk counts,
   handling time, complaints), `SentimentTypeNone`.
8. **Additional dimensions**: 3 to 5 meaningful breakdowns (region, channel, product group, account) make useful
   contributor insights; more dilutes them. Calculated dimensions are allowed. Do not put the breakdown in the
   metric name (`Revenue_mtc`, not `Revenue_by_Region_mtc`).
9. **Time comparisons** (`primaryTimeComparison`, `secondaryTimeComparison`, for example `PriorPeriod`,
   `PriorYear`) are top-level optional fields; leaving them to the Tableau Next metric view is fine. They did not
   make agent answers to "grew most, last 3 months versus the 3 before" correct (Nov 2026); for those, use the
   calculated period and change measures in `ai-readiness.md` section 6.
10. **Single snapshot.** If the time field has one populated date, disable `CurrentTrend`, `TrendChangeAlert` and
    `ComparisonToExpectedRangeAlert`, say "single snapshot" in the description, and re-enable them when history
    exists.

## 4. Metric filters

A filter makes the scope part of the metric definition (for example "West region revenue"):

```json
"filters": [{"fieldName": "Account.Account_Region", "operator": "Equals", "values": ["West"]}],
"filterLogic": "1"
```

- `fieldName` is qualified `Object.Field`; a bare name gives the "not found in Metric Definition" error.
- A **calculated dimension** is filtered by its bare apiName (`"fieldName": "Order_Day_clc"`) and must be in
  `additionalDimensions` as `{"calculatedFieldApiName": "Order_Day_clc"}` (production, 2026-11-09). This is how to build
  period cards ("Orders Today", "Orders, Last 7 Days") on one count measure: a period dimension (`Today`, `Last 7 days`,
  `Earlier`) plus a filter per metric, because metric widgets have no time range of their own (Tableau Next toolkit,
  `GOTCHAS.md`, "Dashboard filters, period cards").
- `filterLogic` is required next to a non-empty `filters` (`"1"`, `"1 AND 2"`, ...).
- Operators (June 2026): `Equals`, `In`, `NotIn`, `Contains`, `NotContains`, `GreaterThan`, `LessThan`,
  `Between`, `StartsWith`. SQL-style `EQUAL`, `NOT_EQUAL`, `GREATER_THAN_OR_EQUAL` are rejected; there is no
  `>=`, `<=` or `!=`.
- Add the filter field to `additionalDimensions`.
- A conditional calculated measure (`AVG(IF [T].[Level] = 'X' THEN [T].[Score] END)`) is often better than a
  metric filter: it is composable and works in charts too.

## 5. Updating a metric

`PATCH .../metrics/{name}` returns **405**. `PUT` replaces the definition with exactly what you send. A partial
PUT returns **200** and silently empties `additionalDimensions`, re-derives `insightsSettings`, and orphans the
identifying dimension, which then breaks the metric in the UI. Always:

1. `GET .../metrics/{name}`;
2. change the field(s) in the full body;
3. strip `id`, `createdBy`, `createdDate`, `lastModifiedBy`, `lastModifiedDate`, `url`;
4. `PUT` the complete body;
5. `GET` again and confirm `additionalDimensions` and `insightsSettings.identifyingDimension` survived.

`scripts/sdm_rest.py merge-put` does steps 1 to 4.

## 6. Verify

Creation success is not data success. A metric can be accepted and return zero rows (empty source, a filter that
excludes everything). Query the underlying calculated measure through the semantic query endpoint
(`querying.md`) with the metric's time field and one additional dimension, and compare with SQL. Note that the
metric query shape (`structuredMetricQuery`) cannot group by a dimension on v66.0 (section 5 of
`querying.md`), so dimension checks go through the measure.

## Conflicting guidance

| Topic | Recommended | Other guidance | When the other side applies |
|---|---|---|---|
| Update method | GET, modify, `PUT` the whole body (PATCH 405 and the partial-PUT data loss confirmed live in June and August 2026). | One reference says `PATCH .../metrics/{name}` does a partial update. | Not observed working. |
| Field names in the body | `measurementReference.calculatedFieldApiName` for a calculated measure, or `measurementReference.tableFieldReference` for a base measure (Jun 2026), plus `timeDimensionReference.tableFieldReference` (live June to October 2026; the self-hosted MCP create tool also rejected bodies without `measurementReference`). | One reference uses `calculatedMeasureName` and `timeFieldReference`. Superseded: this toolkit's earlier rule "The calculated measure must exist first", which implied that a metric can only be built on a calculated measure. | `calculatedMeasureName` / `timeFieldReference`: not observed working; do not use. |
| `tableFieldReference.fieldApiName` format | The field apiName exactly as stored on the SDM object (rule 3); read it from the model GET. | One reference (July 2026) says time and insight references must be "fully qualified" as `<dataObject>_<field>` (for example `Case_CreatedDate`), and that a short name is accepted but the metric does not appear in the UI. | Only where the stored apiName really is `<dataObject>_<field>`, as in models whose fields were auto-bound with object prefixes. Do not build the name by concatenation. |
| Insight types | The list in rule 6. | One reference lists `AnomalyAlert`. | Not seen in any live metric; leave it out unless `payload_examples` in your org shows it. |
| `identifyingDimension` | Always set it, nested, and include it in `additionalDimensions`. | The vendor generator auto-creates `insightsSettings` only when additional dimensions are given. | Always pass at least one additional dimension so it can be generated, or set it yourself. |

Metric design patterns (ratio, weighted, cumulative, time-to-close): see the Tableau skills (`tableau-semantic-authoring`, `references/metric-design.md`).

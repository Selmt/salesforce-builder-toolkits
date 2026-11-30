# Calculated insights: create, copy, SQL quirks

Collected June–October 2026 on several orgs (including one where many CIs were authored over the Connect API through a
Data 360 MCP server, and one where CIs were copied between orgs).

## 1. Create body

```
POST /services/data/v66.0/ssot/calculated-insights
{
  "apiName": "Account_Engagement_Score__cio",
  "displayName": "Account Engagement Score",
  "definitionType": "CALCULATED_METRIC",
  "expression": "SELECT ...",
  "publishScheduleInterval": "NotScheduled",
  "dataSpaceName": "default"
}
```

Template: `templates/calculated-insight-post.json`.

- `apiName` ends in `__cio`. The display label is **`displayName`**: `label` is refused with
  `JSON_PARSER_ERROR Unrecognized field "label"` (production org, 2026-11-08; the spec's
  `CdpCalculatedInsightInputRepresentation` lists `displayName`). This body showed `label` until 2026-11-08.
- `definitionType` is `CALCULATED_METRIC`.
- **Only the SQL travels.** Do not send `dimensions` or `measures`; the platform derives them from the `SELECT`
  aliases.
- `publishScheduleInterval` write values: `NotScheduled`, `ExternallyManaged`, `One`, `Six`, `Twelve`, `TwentyFour`,
  `SystemManaged`, `Streaming`. Reads return `NOT_SCHEDULED`, `ONE`, `SIX`, `TWELVE`, `TWENTY_FOUR`; translate.
- With `NotScheduled`, omit `publishScheduleStartDateTime` and `publishScheduleEndDate` even though the spec marks the
  start date required.
- With a real schedule (`One` … `TwentyFour`), send `publishScheduleStartDateTime` (ISO 8601, for example
  `2026-11-01T00:00:00Z`). Without it the create was refused with `schedule start time is required` (MCP-session
  notes, Jul 2026).
- Notes written against an MCP server's CI tool use other names (`sqlQuery`, `publishScheduleType` with `Manual` /
  `Hourly` / `TwentyFour`, `targetDataModelObjectName`). Those are tool parameter names, not the Connect REST body;
  the spec's `CdpCalculatedInsightInputRepresentation` has `expression` and `publishScheduleInterval` as above (README,
  conflict 10).
- Optional `"queryDialect": "DCSQL"` selects the dialect that accepts CTEs and subqueries (§3). An unscheduled DCSQL
  CI fails to save, so do not combine it with `NotScheduled`.
  **`queryDialect` needs API v67.0 or later** (production org, 2026-11-08): at v66.0 the create is refused with
  `Unrecognized field "queryDialect"`; the same body at `/services/data/v67.0/ssot/calculated-insights` was accepted
  with `publishScheduleInterval: TwentyFour` and a start time. A DCSQL CI with three CTEs (`WITH a AS (...), b AS
  (...), c AS (...) SELECT ... FROM a JOIN b ... LEFT JOIN c ...`) ran with `SUCCESS`. Read it back at v67.0 too.
  In DCSQL, cast to text with `CAST(x AS VARCHAR)`: `STRING` is refused (`type "STRING" does not exist`).
- Read `dataSpace`, write `dataSpaceName`.
- The create usually fires the first run. A CI that never ran holds no data; verify `lastRunStatus=SUCCESS`, not
  existence. Create to ACTIVE took about 20 s for simple CIs. A scheduled DCSQL CI stayed `ACTIVE` with
  `lastRunStatus` empty and 0 rows until `POST /ssot/calculated-insights/{apiName}/actions/run` (production org,
  2026-11-08); run it explicitly when the read-back shows no run.

## 2. Copying a CI between orgs

1. `GET /ssot/calculated-insights/{apiName}`; unwrap (single-record responses come in several shapes).
2. **HTML-unescape `expression`** (`&gt;`, `&lt;`, `&#39;`, `&quot;`, `&amp;`). Posting it escaped is refused with
   `ENTITY_SAVE_ERROR ... no viable alternative at input '... &gt;'`. Unescape `description` too, or it is silently
   double-escaped (`&amp;gt;`).
3. Build the create body above from `apiName`, `label`, `description`, unescaped `expression`, translated
   `publishScheduleInterval`, `dataSpaceName`.
4. Check every DMO and CI the SQL references exists in the target, including `KQ_` columns (`Cannot find type for node
   <dmo>.KQ_<field>__c`) and that each referenced DMO is mapped (`Cannot find type for node <dmo>` for an unmapped one).

Drift comparison: Data Cloud rewrites stored SQL. It strips `/* */` and `--` comments and folds `LEFT|RIGHT|FULL OUTER
JOIN` to `... JOIN`. Normalise both before comparing; post the source text verbatim. Ignore `dataSource.type`
(flips between `DATA_MODEL` and `STREAMING_DATA_MODEL` on consecutive reads) and `dataSource.sourceApiName` (a
different arbitrary field on every GET).

Do not take a CI population from `metadata-entities?entityType=CalculatedInsight`: it also lists per-grain
materialisations (`<ci>__cio_DAY`, `_HOUR`, `_MONTH`, `_QUARTER`, `_YEAR`).

## 3. SQL constraints

### The DCSQL dialect

Calculated insights now have a second SQL dialect, selected with `"queryDialect": "DCSQL"` on the Connect API create
body. It accepts common table expressions (`WITH ... AS`) and `FROM (subquery)`. A query using `COUNT(DISTINCT CASE
...)` inside a `FROM` subquery failed only because of an unrelated bug. Known issues in this dialect: relationship generation, and a DCSQL CI with no schedule fails to save, so give it a publish schedule. This comes from August 2026. Not yet
verified against a live org with this toolkit; read the CI back and check `lastRunStatus` after the create.

- **Do not chain a DCSQL CI on another CI (observed 2026-11-25):** a DCSQL CI selecting `FROM Base__cio` fails during Spark SQL generation in ~2 s (`PROCESSING_FAILED`, 0 rows; platform logs: `Unable to generate Spark SQL for CI... syntax error: got ')', expected one of: <identifier>, WITH, AS, '*', '.', '(', '['`, `SQLSTATE 42601`) because `cdp-insights-engine` wraps the base CI name in parentheses (`FROM ( Base__cio)`). Workaround: inline the shared CTEs in a single-pass DCSQL CI reading source DMOs directly.

- **Date and interval arithmetic (sandbox, 2026-11-25, v68.0):** with `"queryDialect": "DcSql"` on create or PATCH use
  DC-SQL date syntax: `INTERVAL '1 day'` and `DATEDIFF('day', earlier, later)`. Do not use the Spark/AnsiSql
  `DATE_ADD` / `DATE_SUB` forms in a DCSQL CI.
- **Timezone trap in `EXCEPT` parity checks (sandbox, 2026-11-25, v68.0):** a CI run evaluates
  `DATE_TRUNC('day', ts)` in the org's timezone (midnight at `+02:00` is stored as `2020-09-16T22:00:00+00:00`),
  while `POST /ssot/query-sql` evaluates it in UTC (`2020-09-17T00:00:00+00:00`). An `EXCEPT` between a materialized
  `<CI_Name>__cio` and the same SQL run over the query API then shows a false 100% diff. Exclude or normalize the
  `DATE_TRUNC`-derived timestamp columns before comparing.

A DCSQL CI still cannot produce rows for keys that have no source rows. The missing-zero problem below is unchanged.

### Default dialect

The table below applies to the default dialect (no `queryDialect`). The earlier statements that subqueries and
`COUNT(DISTINCT x)` are "not supported" without qualification are kept in the README under "Conflicting guidance",
conflict 7.

| Pattern | Result | Use instead |
|---|---|---|
| `FIRST(CASE WHEN ... END)` | `Aggregation function FIRST cannot be nested with CASE function, only SUM/COUNT(CASE...) is allowed` | `FIRST(Dmo__dlm.field__c)` on a direct column; or `SUM(CASE WHEN cond THEN 1 ELSE 0 END) AS flag__c` |
| `GROUP BY alias` | API error | `GROUP BY Dmo__dlm.Field__c` (fully qualified) |
| Subqueries | not supported in the default dialect | chain CIs (one CI reads another's output), or use the DCSQL dialect |
| `FROM <Object>__dll`, or a join to a DLO | `Table not found: <Object>__dll`. CI SQL reads DMOs (`__dlm`) and other CIs (`__cio`) only | Map the DLO to a DMO and select from the DMO |
| `CAST(x AS FLOAT)` | `FLOAT is not a valid type` | compute raw numbers and format downstream; `CAST(x AS DECIMAL(10,2))` or `DOUBLE` was reported to work (MCP-session notes, not re-tested here) |
| `COUNT(DISTINCT x)` | not supported in the default dialect | `APPROX_COUNT_DISTINCT(x)`, or the DCSQL dialect |
| `CURRENT_DATE - INTERVAL 30 DAY` | `INTERVAL is not supported` | `date_add(Dmo__dlm.date__c, 30) >= current_date()`. `DATEADD(day, -30, CURRENT_DATE)` and `DATE_SUB(CURRENT_DATE, 30)` were also reported (MCP-session notes, not re-tested here) |
| `TOP N` | not supported | `LIMIT N` |

Carrying a reason flag between CIs: compute `SUM(CASE WHEN ... THEN 1 ELSE 0 END) AS is_overdue_flag__c` in the source
CI and `FIRST(Source_CI__cio.is_overdue_flag__c) AS is_overdue_flag__c` downstream; interpret 0/1 in the consuming UI.

A CI reads a missing child row as no row, not as zero, in either dialect. If a downstream decision needs explicit
zeros, see the decision-facts pattern in `../data360-byoc-toolkit/`.

### Test the SQL before the create

**`/ssot/calculated-insights/actions/validate` can answer `API_DISABLED_FOR_ORG`** ("This feature is not supported
for this org") (sandbox, 2026-11-25, v68.0), even on an org where DCSQL CIs create, PATCH and run cleanly. Do not
depend on it: validate the SQL with `POST /ssot/query-sql` and `LIMIT 20` instead.

CI errors are often terse (`Query failed` with no detail). Run the `SELECT` through the query API first; it names the
column or table it cannot resolve:

```bash
python3 scripts/d360_rest.py <TARGET> SQL "SELECT ... FROM <Dmo>__dlm ... LIMIT 10"
# = POST /ssot/query-sql {"sql": "...", "rowLimit": 10}
```

The query engine accepts more than the default CI dialect (subqueries, `COUNT(DISTINCT)`, DLOs), so a passing query
proves the names, not the dialect; check the table above as well. Then create, run, and poll:

1. `POST /ssot/calculated-insights` (the create fires the first run).
2. If it needs a re-run: `POST /ssot/calculated-insights/{apiName}/actions/run` (answers with a run id and a queued
   status).
3. Poll `GET /ssot/calculated-insights/{apiName}` until `lastRunStatus` is terminal (`SUCCESS` or a failure).
4. Read the output: `SELECT * FROM <apiName> LIMIT 10` through the query API.

## 4. Editing

- Adding a dimension by PATCH fails unless it is a key qualifier dimension: `CI X cannot be edited because the newly
  added dimension Y is not an eligible KQ dimension`. Delete and recreate.
- A PATCH that changes only the SQL with the same dimension and measure aliases works in place (sandbox, 2026-11-25,
  v68.0). `PATCH /services/data/v68.0/ssot/calculated-insights/{apiName}` with
  `{"displayName", "description", "expression", "queryDialect": "DcSql"}` succeeded on live DCSQL CIs, kept the IDs
  (no delete and recreate), and a following `POST .../actions/run` ended `SUCCESS` with 0-diff SQL parity against the
  previous output. This replaces the earlier "treat as delete and recreate" stance (README, conflict 10) for that case
  only. Delete and recreate stays the required path whenever a dimension or measure alias changes, or the PATCH is
  rejected. Read back the expression, the derived dimensions and measures, and `lastRunStatus` after each PATCH.
- Switching to `NotScheduled` by PATCH can fail when `publishScheduleStartDateTime` is already set. Delete and recreate
  with no date fields.
- Stale `FieldSrcTrgtRelationship` records referencing missing field definitions: delete and recreate the CI.
- Recreating a CI that a data graph uses: keep the dimension and measure aliases identical and the graph keeps
  resolving it; change them and the graph must be recreated after the CI. A graph cannot be created while a CI it
  names is missing.

## 5. Deleting

- Delete in reverse dependency order (leaf CIs first). About 8 s between deletes; the platform processes them
  asynchronously.
- `DELETE_FAILED` naming a dependency: a downstream CI is still being processed, or a data graph consumes this CI.
  Wait 10–15 s and retry for the first; clear the graph for the second (`data-graphs.md`).
- A CI in `DELETING` is still in flight; do not re-issue.
- Find consumers: `GET /ssot/data-kits/ANYKIT/components/<ci>/dependencies?componentType=CalculatedInsight`.

## 6. Status values

| Status | Meaning |
|---|---|
| `ACTIVE` | Live and queryable (check `lastRunStatus` too) |
| `PROCESSING` | Building; normal right after create |
| `DRAFT` | Created, not published |
| `DELETING` | Delete in progress |
| `FAILED` / `ERROR` | Build or publish error; check the expression and referenced columns |

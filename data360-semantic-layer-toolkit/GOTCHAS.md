# Gotchas

Every semantic-layer failure met so far (June to November 2026), with the cause and the fix. Dashboard and
visualization errors are in `../tableau-next-toolkit/GOTCHAS.md`; MCP tool bugs are also listed in
`runbook/mcp-and-api-surfaces.md`.

## Models, objects and fields

| Symptom | Cause | Fix |
|---|---|---|
| `DMO/CI/DLO does not exist` | Source name without its type suffix, or wrong `dataObjectType`. | `__dll` → `Dlo`, `__dlm` → `Dmo`, CI table name → `Cio`. |
| `The Semantic Model API Name can only contain underscores and alphanumeric characters ...` | Malformed model apiName. | Start with a letter; no spaces, no `__`, no trailing `_`; up to 80 characters. |
| Model named after the customer or one report (`<Customer>_Maps`) had to be rebuilt (2026-11-08) | A model serves many reports in one org with one company; the apiName cannot be renamed | Name it by business domain, generic and reusable (`CRM_Sales_and_Service_Analytics`), never the customer, project or a single dashboard; propose and confirm before creating. Renaming = recreate under the new apiName with an idempotent build script, verify, delete the old one |
| A map needs coordinates but the CRM has only postcodes (2026-11-08) | Tableau Next maps read numeric latitude/longitude fields; there is no geocoding by postcode or city in the semantic layer | Load a postcode reference (for Switzerland: swisstopo `ortschaftenverzeichnis_plz_4326.csv`, one row per postcode, largest address share) as a stream, map it to a custom DMO, and add it **once per fact** as its own data object (`Account_Location`, `Lead_Location`, ...) joined on the postcode: no diamond, each map has its own path |
| Generic timeout or "Unexpected error" on model create, then `Unique constraint violated` on retry | A create with many objects persisted 10 to 30 s after the timeout. | Create with one anchor object; after a timeout wait 30 s and list models; never blind-retry. |
| Field apiNames like `first_name1`, `Data_Source58`; formulas and visualizations break after a rebuild | `shouldIncludeAllFields: true` suffixes every auto-bound apiName unpredictably. | `shouldIncludeAllFields: false` and bind fields one by one with chosen apiNames, or always read names back. |
| `PATCH` on a data object, base field, metric or relationship returns `405 METHOD_NOT_ALLOWED (Allowed are DELETE, GET, HEAD, PUT)` | These resources support full replacement only. | GET, change, strip read-only fields, PUT the complete body (`scripts/sdm_rest.py merge-put`). |
| Model-level change through the MCP wiped every object, relationship and calculated field | `d360_sdm_update` is a full replace. | REST `PATCH /ssot/semantic/models/{model}` with model-level fields only; export the model before any model-level write. Newer MCP write tools (hosted `d360_sdm_*`, Tableau Next `update_semantic_model` using `patchSemanticModel`; Sep to Oct 2026) may behave differently: test each on a copy of the model first (`runbook/mcp-and-api-surfaces.md`). |
| Bare model GET shows no calculated fields or metrics | Children are not always embedded. | GET `.../calculated-dimensions`, `.../calculated-measurements` (`{"items": [...]}`) and `.../metrics` (`{"metrics": [...]}`) separately. |
| Model GET parsing finds no `objects` or `dimensions` | The keys are `semanticDataObjects`, `semanticDimensions`, `semanticMeasurements`, `semanticRelationships`, `semanticLogicalViews`. | Parse those keys. |
| A formula, relationship or metric cannot find a field or object that was just created | `apiName` was omitted or collided, so the server generated one (sometimes `<Name>_00D...`, with an org id fragment). | Always send `apiName`; read the stored name from the POST response or a GET before referencing it. |
| Non-Sum base measure rejected (`Avg`, `Average`) or breaks visualizations | Base measures are reliable only with `Sum`. | `Sum` on base measures; other aggregations as calculated measures. |
| `POST_BODY_PARSE_ERROR ... Invalid Semantic Aggregation Type: Avg` on a base measure (production, 2026-11-09) | The enum value is `Average`, not `Avg`. `Average` was accepted on a DLO measure | Still prefer `Sum` base measures and compute averages as `SUM(x) / SUM(n)` calculated measures |
| Top-level data object `filters` rejected on `PUT`: first `Filter logic is empty`, with `filterLogic: "1"` then `This filter isn't valid` (production, 2026-11-09) | Object-level filters work inside logical views, not on plain data objects | Make the rows unjoinable instead: a join-key column that is NULL on rows the object should not see (`Score_Moment_Id` filled only on score rows); a second semantic object on the same DLO can join on the other key |
| Same DLO needed twice with different joins | | Two semantic data objects may point at the same `dataObjectName` (production, 2026-11-09) |
| DMO objects in a model built on DLOs | | Allowed; small DMOs (bridges such as moment interactions) next to precomputed DLOs worked (production, 2026-11-09) |
| `Semantic entities with API names [X] already exist in base models` | apiNames are unique across the model and its base models | Pick another apiName, or use a standalone model |
| A model is suddenly empty after an update that returned 200 | `PUT /ssot/semantic/models/{model}` with a partial body replaces the whole model and deletes every object, field, relationship, view, parameter, grouping, hierarchy and filter (sandbox, 2026-10-24). | `PATCH` the model; `PUT` only single members, each with its complete body. |
| Hierarchies and model filters vanish after a deploy | Even a complete-body model `PUT` deletes every dimension hierarchy and model filter, including ones in the body. The Tableau Semantics IDE extension's Deploy is that PUT (extension v0.0.24, sandbox 2026-10-24). | Repair drift member by member (`runbook/moving-models.md` section 7). After any extension deploy, re-create hierarchies and filters through their member endpoints. |
| A model created in one POST has no hierarchies or model filters | A model-level create silently drops both (sandbox, 2026-10-24). The extension's Clone uses that POST; the server's `POST .../clone` keeps them. | POST hierarchies and model filters after the create. |
| Text in a copied model reads `&#39;`, or a copied formula no longer parses | Expressions, descriptions and labels come back HTML-escaped on GET (sandbox, 2026-10-24). | HTML-unescape every string before posting it back (`runbook/moving-models.md`). |
| `clone` produces a model with an unexpected apiName | `POST .../clone` ignores the `apiName` you send and names the copy from the label plus a counter (`My_Model_1`) (sandbox, 2026-10-24). | Read the apiName from the response. |
| `Validate` returns 405 | The accepted method differs by org: earlier builds accepted only `POST` (GET 405, June to August 2026); a retail production org accepted only `GET` (`POST` 405 "Allowed are GET,HEAD", October 2026). | Try `POST .../validate` with an empty body and fall back to `GET` on 405; `sdm_rest.py validate` does this. A valid model returns `"isValid": true`. |

## Relationships and graph

| Symptom | Cause | Fix |
|---|---|---|
| `The field with API name (X__c) used in the relationship (...) could not be found in the data object or logical view (...)` | Source column used as a join key. | Use the semantic apiName of the bound field. |
| `Required fields are missing: [MasterLabel]` | `label` omitted. | Always send `label`. |
| `JSON_PARSER_ERROR: unexpected array` or `Cannot deserialize value of type java.lang.String from Array value ... ["criteria"]` | MCP relationship tool sends `criteria` as a string. | REST with `criteria` as a native array. |
| `405` from `d360_sdm_relationship_update` | Tool uses PATCH. | REST `PUT` with the full body. |
| Relationship body with `operator` / `leftSemanticDefinitionFieldApiName` rejected | Wrong key names. | `joinOperator`, `leftSemanticFieldApiName`, `rightSemanticFieldApiName`, field types `TableField`. |
| Relationship rejected as cyclic | Two paths between the same objects (diamond). | One child alias per path, or embed the shared child in a logical view per path. |
| `Expression across multiple fact trees is not supported.` on validate | A measure spans disconnected parts of the graph, often after a relationship delete. | Restore the relationship or rewrite the measure within one subgraph; validate after every delete. |
| A join returns 0 rows | Wrong key pair, or the path needs bridge hops (engagement data keyed to source individuals, not unified ones). | Count key overlap in SQL first; model the bridge (unified ↔ link ↔ source). |
| Agentforce session counts or durations inflate when joined to users or agents | `ssot__AiAgentSessionParticipant__dlm` has one row per message, not per participant (production, 2026-10-25). | Join all user rows in a one-to-many logical view and read them only through `{ FIXED [Session].[Session_Id] : MAX(...) }` dimensions (full coverage, no fan-out, 2026-10-27); `COUNTD` on Ids (`runbook/models-and-relationships.md` section 6). |
| Row counts inflate when grouping by a joined column | One-to-many or duplicated reference table (fan-out). | Measure baseline vs grouped totals; `COUNTD` on hub keys; never aggregate through duplicated tables. |
| Logical view POST fails with 500 `element cannot be mapped to a null key` | A required nested field is missing (inner object `label`, `filterLogic`). | Clone the shape from a GET of a working view; add the missing field. |
| Logical view filter operator rejected (`EqualTo`, `EQ`) | Operator vocabulary is `Equals`, `IsNotEmpty`. | Use those; inside the view's relationships the key is `joinOperator`. |
| The UI will not add more than 9 fields to a logical view | UI limit. | `PATCH` or `PUT` `.../logical-views` over REST (confirmed, Aug 2026). |
| Logical view write rejected on duplicate field names | The API enforces unique field names inside one logical view (Sep 2026). | Rename the duplicates before the write. |
| Custom-SQL logical view create rejected over the API | Custom-SQL logical views now require the referenced data objects in the body (Aug 2026). | List every data object the SQL reads. |
| No documented body for a custom-SQL logical view | The Connect API spec has no schema for it. | `templates/logical_view_custom_sql.json`, proven on a production org (2026-11-03): `semanticViewTypeEnum: CustomSQL`, SQL in `customSQLV2`, one inner object with `dataObjectType: CustomSQL` whose fields name the SQL aliases, sources in `referenceIntegritySemanticDataObjects` with `customSqlIdentifier`. Copy the shape from any app model that has one (Agent Analytics models do). |
| Re-running a build script fails on every relationship with `Semantic entities with API names [X] already exist in base models` (production, 2026-11-19) | The relationships already exist; the script's existence check missed them | Check names against `GET .../semantic/models/{model}/relationships` (returns the full list, 32 here) before posting, and treat this error on a relationship as "already created" |
| Need OR between logical-view filters (several allowed values) | Filters only offer `Equals` and `IsNotEmpty`. | One `Equals` filter per value and a `filterLogic` such as `1 AND (2 OR 3 OR 4)`; stored and applied as written (production, 2026-11-03). |

## Parameters, groupings, hierarchies, model filters, logical views

Measured on a sandbox, 2026-10-24 (`runbook/moving-models.md` sections 5 and 6).

| Symptom | Cause | Fix |
|---|---|---|
| Every query on a model fails with "Semantic Grouping `<NAME>` of type Bin must have a binDimension", while `validate` says `isValid: true` | A bin grouping created over REST is stored with `configuration: {}`, whatever `binDimension` is sent (17 shapes tried). | Create bins in the UI. A REST copy must refuse a model with a bin rather than copy it. |
| `The configuration for grouping type binDimension is missing value Bin` | Posting a bin with the empty configuration its own GET returned. | Same as above; a bin cannot be round-tripped over REST. |
| `The configuration of Group Dimension groups must have a defined name` | Value group without `name`. | `configuration.groupDimension.groups[{name, values}]`. |
| `Make sure that the default value is in the list for parameter` | A `List` parameter's `defaultValue` given as a raw value. | Give one of the `allowedValues` **display names**; each value needs `displayName`. |
| `Invalid Semantic Parameter Type` | Wrong `type`. | `All`, `List` or `Range`. |
| `Level semantic definition type is required` / `Duplicate level position` | Hierarchy level missing `definitionType`, or two levels with one `position`. | `{definitionType: "CalculatedDimension", definitionApiName, position}` with unique positions. |
| A hierarchy cannot be changed or removed | No member path exists; the collection allows GET, HEAD and POST only. | Plan it right first time; it goes only when its model is deleted. |
| `Semantic entity (<VIEW>) doesn't exist` when creating a relationship | The relationship joins into a logical view that has not been created yet. | Create logical views before model-level relationships. |
| `GET .../logical-views` returns 405 | The collection is POST-only. | Read views from the model GET (`semanticLogicalViews`); `GET .../logical-views/{name}` works. |
| `validate` reports `MODEL_GRAPH_DISCONNECTED` and queries fail | A model filter plus any object or view not joined to the rest of the graph. | Join every object and view, or remove the model filter. |

## Formulas

| Symptom | Cause | Fix |
|---|---|---|
| Free text has to become a category (survey comments, reasons), and a DCSQL transform refuses `ai_classify` (sandbox, 2026-12-23, v66.0) | AI functions are not accepted in transforms | A calculated dimension `AI_CLASSIFY([Object].[Field], 'Cat A, Cat B, Other')` (also `AI_SENTIMENT`) works in the semantic engine gateway, also as an inline `calculatedField` with `ROW_GROUPING`. It is evaluated at query time, the text must be in the model, a Data 360 report cannot use it, and nobody can correct a label |
| `mismatched input 'IS' expecting {THEN, AND, OR, ...}` | SQL `IS NULL` / `IS NOT NULL`. | `ISNULL(x)` / `NOT ISNULL(x)`; for text add `OR x = ''`. |
| `Unsupported function: isblank` | `ISBLANK`. | `ISNULL(x) OR x = ''`. |
| `mismatched input '[...]' expecting {AND, OR, IN, ...}` inside `COUNT(` | `COUNT(DISTINCT x)`. | `COUNTD(x)`. |
| `mismatched input 'IIF' expecting {...}` | `IN (...)` inside `IIF`. | Chain `x = 'a' OR x = 'b'`. |
| `mismatched input 'LIKE' expecting {THEN, ...}` | `LIKE`. | `CONTAINS(x, 'p')`. |
| `Unsupported function: date_diff` | `DATE_DIFF`. | `DATEDIFF('hour', a, b)`. |
| Field rejected although the formula looks right; it contains `'On Track (5-8)'` | The validator parses inside string literals and reads `Track (` as a function call. | No parentheses in string literals; thresholds go in the description. |
| `Invalid function 'SUMIF'` | Not supported. | `SUM(IF ... THEN ... ELSE 0 END)`. |
| `POST_BODY_PARSE_ERROR: Invalid Semantic Aggregation Type: Avg` | `totalAggregationType: "Avg"`. | `"Average"`. |
| `AggregativeFunction-level calculated fields require UserAgg` | `level: "AggregateFunction"` sent with another `aggregationType` such as `Sum` (confirmed, Jul 2026). | `aggregationType: "UserAgg"` with `AggregateFunction`. |
| Silently wrong (double-aggregated) numbers | `aggregationType` / `level` mismatch, e.g. `Sum` on an expression that already aggregates. | Aggregate in the expression → `UserAgg` + `AggregateFunction`; row-level expression → explicit aggregation + `Row`. |
| `Invalid Data Type` for `Percent`, `Percentage`, `Rate`, `Ratio` | No percent type in the semantic layer. | Number measure scaled `* 100` with `(%)` in the label, only if the base is a 0-1 fraction. |
| A channel-scoped FIXED measure returns the organisation-wide total | FIXED LOD on an object outside the query's join path is evaluated over the whole object. | Put the object on the path (or inside the logical view) and dedupe per key there; reconcile with SQL. |
| A text-parsing field returns NULL on every row although the formula was accepted | `&` inside a `FIND` search literal (for example `'Key&quot;:&quot;'` against HTML-escaped JSON) silently finds nothing (production, 2026-10-25). | Anchor on a plain token and search forward: `MID(x, FIND(x, '202', FIND(x, 'StartDateTime')), 10)`. Probe the formula inline first (`runbook/querying.md`, "Debugging a formula without creating a field"). |
| A date comparison differs from SQL by a few rows, and between users | The semantic engine renders DateTime fields in the **viewer's time zone** (`+02` for a Zurich user), while SQL uses UTC; a date parsed from text has no zone (production, 2026-10-28). | Compare like with like, or accept and document the difference; there is no reliable UTC conversion in formulas (fixed offsets break at daylight-saving changes). For exact UTC figures use SQL. |
| `merge-put` of a calculated field fails with `Formula validation failure: token recognition error at: '&'` | GET returns expressions HTML-escaped (`&lt;`, `&#39;`); PUTting them back unchanged breaks the formula (2026-10-28). | `sdm_rest.py merge-put` now unescapes the GET body before the PUT. With other tools, `html.unescape` every string first. |
| `COUNTD(IF [Flag_clc] = 'No match' THEN ... END)` returns NULL, although grouping by `Flag_clc` shows the No-match rows | The flag tests `ISNULL()` on a field of a left-joined (optional) view; inside a measure the unmatched rows never test as NULL (production, 2026-11-03). Counting the matched side works. | Count the matched side and derive the rest: `[All_clc] - ZN([Matched_clc])`. `ZN` matters: in a group with no matches the matched count is NULL. |
| A same-day or lag rate makes manual work look as timely as automated work | Records entered before the event (meetings planned ahead in the calendar) count as "same day or before". | Measure timeliness only on records saved after the event started; offer an entry-type dimension (logged after, planned ahead) for filters (production, 2026-11-03). |
| A text-extraction SQL returns NULL on every row | `REGEXP_EXTRACT(col, pattern)` without a group index returned NULL in Data 360 SQL (production, 2026-11-03). | `REGEXP_SUBSTR(col, pattern)` returns the match; it also works inside `customSQLV2`. |
| `COUNTD(IF [Flag_clc] = 'No match' THEN ... END)` returns NULL, although grouping by `Flag_clc` shows the No-match rows | The flag tests `ISNULL()` on a field of a left-joined (optional) view; inside a measure the unmatched rows never test as NULL (production, 2026-11-03). Counting the matched side works. | Count the matched side and derive the rest: `[All_clc] - ZN([Matched_clc])`. `ZN` matters: in a group with no matches the matched count is NULL. |
| A same-day or lag rate makes manual work look as timely as automated work | Records entered before the event (meetings planned ahead in the calendar) count as "same day or before". | Measure timeliness only on records saved after the event started; offer an entry-type dimension (logged after, planned ahead) for filters (production, 2026-11-03). |
| A text-extraction SQL returns NULL on every row | `REGEXP_EXTRACT(col, pattern)` without a group index returned NULL in Data 360 SQL (production, 2026-11-03). | `REGEXP_SUBSTR(col, pattern)` returns the match; it also works inside `customSQLV2`. |
| A Calculated Dimension label shows `Very Low &lt;20%` in query results | `<` inside a formula string literal is HTML-encoded to `&lt;` on REST save and rendered literally by the Semantic Engine Gateway (sandbox, 2026-11-25, v66.0). | Avoid `<`, `>`, `&` and `'` in string literals: write `'Very Low Under 20%'`. |
| Calculated measure create fails `POST_BODY_PARSE_ERROR: Invalid value for Invalid Sentiment Type: SentimentTypeNeutral` | `SentimentTypeNeutral` is not a valid `sentiment` (sandbox, 2026-11-25, v66.0). | Use `SentimentTypeNone`, `SentimentTypeUpIsGood` or `SentimentTypeUpIsBad`. |
| A measure returns NULL for all rows | Source field 100 % null (seen on a "time to close" field). | Check population in SQL; rebuild from raw dates, e.g. `AVG(DATEDIFF('hour', [Case].[CreatedDate], [Case].[ClosedDate]))`. |
| A ratio such as `100 * (SUM(a) / SUM(b) - 1)` returns coarse values (here only 0 or 10 for every branch, real values -2.6 to +12 %) (2026-11-19) | The engine rounds the quotient `SUM(a) / SUM(b)` to one decimal before the next operation | Subtract and multiply before dividing: `100 * (SUM(a) - SUM(b)) / SUM(b)`; reconcile one row against SQL. A calculated measure is updated with `PUT` of the full body (strip `createdBy`, `createdDate`, `lastModifiedBy`, `lastModifiedDate`, `id`, `url`); `PATCH` returns 405 |
| Calculated dimension rejected: "All result values must have the same type", naming DateTime and expecting Date (production, 2026-11-19) | `IF` branches mix a Date (`TODAY()`, a Date field) with a DateTime field such as `CreatedDate` | Wrap the DateTime in `DATE()` in every branch: `DATEDIFF('day', DATE([Case].[Created_Date]), TODAY())`. After editing the generator script, delete `__pycache__` if the old formula still appears |

## Metrics

| Symptom | Cause | Fix |
|---|---|---|
| Metric UI crashes: `Cannot read property 'identifierDimensionReference' of undefined` | No nested `insightsSettings.identifyingDimension.identifierDimensionReference`. | Set it, and list the same field in `additionalDimensions`. |
| `Validation Failed: ... Insight dimension (<Table>.<Field>) is missing from the metric additional dimensions.` | Superset rule broken at create. | Add the field to `additionalDimensions`. |
| Metric created but unqueryable: `Metric Definition Filter Field <Field> is not found in Metric Definition.` | Filter field missing from `additionalDimensions`, or `fieldName` not qualified `Object.Field`. | Qualify it and mirror it into `additionalDimensions`; add `filterLogic`. |
| Metric filter operator rejected | SQL-style operators. | `Equals`, `In`, `NotIn`, `Contains`, `NotContains`, `GreaterThan`, `LessThan`, `Between`, `StartsWith`. |
| Insights never appear | `insightTypes` sent as strings. | Array of `{type, enabled}` objects. |
| After an update, breakdowns and identifying dimension are gone | Partial PUT (returns 200) replaced the definition. | GET the full metric, change it, PUT the complete body, GET to confirm. |
| `PATCH .../metrics/{name}` returns 405 | Not supported. | Full PUT. |
| Calculated dimension rejected or missing as a metric breakdown | Referenced as a `tableFieldReference`. | `{"calculatedFieldApiName": "X_clc"}` in `additionalDimensions`, insights references and the identifying dimension (production, 2026-10-25; `runbook/metrics.md` section 2). |
| `measurementReference.calculatedFieldApiName not found` | Calculated measure not created yet, or wrong name. | Create the measure first; read its stored apiName. For a base measure use `measurementReference.tableFieldReference` instead (Jun 2026). |
| Metric renders but its trend follows data loads | Time anchor on a plumbing column. | Re-anchor on a business event date. |
| Trend insights show nothing useful | Only one populated date. | Disable trend insights until history exists; say so in the description. |
| No metric is possible for an object (here premises), so its KPI cards end up as Text charts (production, 2026-11-19) | A metric needs a time dimension, and the DMO has no date field mapped although the DLO has one (`CreatedDate__c`) | Map `CreatedDate` (and a business date) into every DMO that will carry KPIs when the stream and mapping are built; adding it later means a mapping change and a refresh. Exception: a KPI driven by a parameter stays a chart tile anyway, because metric cards ignore dashboard parameters (`../tableau-next-toolkit/GOTCHAS.md`) |

## AI-readiness

| Symptom | Cause | Fix |
|---|---|---|
| `Description: data value too large ... (max length=255)` on a calculated field or metric although the text is shorter | Limit measured after double HTML-encoding (an apostrophe costs 9 characters). | Check the encoded length (`sdm_rest.py desc-check`), or avoid apostrophes, ampersands and quotes. |
| Same error on the model description | Over 255 raw characters. | Shorten; move depth to `businessPreferences` (no limit observed). |
| Model description stored shorter than sent, with no error | Model descriptions over 255 characters can be silently truncated at 255 (Jul 2026). | Keep under 255 raw characters and GET the model to check what was stored. |
| `DataTruncated` on a field description write | Field descriptions above 255 characters fail; bugs (confirmed, Aug 2026). | Stay under 255 after encoding (`sdm_rest.py desc-check`). |
| `POST_BODY_PARSE_ERROR: Invalid value for Invalid Semantic Category: <value>` | `categories` is a controlled enum. | Send `[]`. |
| Agent answers contradict the data's meaning | Missing context (inversions, grain traps, snapshots). | Write them into `businessPreferences` and descriptions; test with the real questions. |
| "Grew most, last 3 months vs the 3 before" through the agent: flipped signs, wrong baselines | The analysis compares periods itself; metric time comparisons and contributor insights don't change it (production, Nov 2026). | Calculated `Last_N`, `Previous_N` and `Change_N` measures with `DATEADD` / `DATETRUNC` / `TODAY()` windows; rank by the change measure (`runbook/ai-readiness.md` section 6). |
| Change measures come back split by month or fiscal month, one period always 0 | The layer groups by the date inside the formula. | A `businessPreferences` paragraph: never group, split or date-filter these measures; agent wording alone was not reliable. |
| An average counts a value several times, or a precomputed weight matches per topic but not overall (production, 2026-11-09) | A measure on a table joined to the fact through a one-to-many bridge is aggregated at its own grain once per dimension value; a weight column fixes one grain only | Keep the measure's table at its own grain (one row per score) and join it like the source model does (score → moment ← moment-interaction → interaction → fact); then per-topic and overall averages both match |
| A count filtered by a field on another object comes back too low | The filter goes through that object's join and drops records without rows there. | Say in `businessPreferences` which object's fields filter the measure. |

## Queries

| Symptom | Cause | Fix |
|---|---|---|
| Group-by returns one row and no dimension column (MCP) | `rowGrouping: true` missing on the dimension. | Add it. |
| `INVALID_API_INPUT ... Expression cannot be null or empty` | `calculatedField {name}` used for an existing calculated field. | `semanticField {name}`. |
| Query rejected on `table` key or sort value | Gateway expects `tableName` and `ASC` / `DESC`. | Fix the keys (`runbook/querying.md` section 2). |
| `USER_ILLEGAL_ARGUMENT_RELATIONSHIP_NO_PATH_ERROR` | Measures from several spokes in one query. | One spoke per query. |
| Metric query cannot group by a dimension | `structuredMetricQuery` has no group-by on v66.0. | Query the underlying measure. |
| `404` on a guessed semantic query path | Wrong endpoint. | `POST /services/data/v66.0/semantic-engine/gateway`. |
| A spot check grouped by a joined dimension shows wrong-looking members (person names instead of branches) with NULL measures (production, 2026-11-19) | The dimension's object is a shared table (all accounts); members with no rows on the fact side come back with NULL, and an unsorted query lists them first | Sort by the measure `DESC` with a limit, as the chart does; the real members then come first and match SQL. Do not "fix" the relationship |
| Results stop at 5,000 rows | Default `limitOptions.limit` | Set `"options": {"limitOptions": {"limit": 50000}}`; when comparing two capped results you compare two samples (production, 2026-11-10) |
| `SQL_GENERATOR|There was an error while processing formula expression` on an inline `calculatedField` holding `COUNTD(IF { FIXED ... } ...)` (production, 2026-11-10) | Inline formulas with aggregates or `FIXED` are not accepted as query fields | Query the rows (row-level dimensions) and compute the rate locally, or create the calculated measure |
| `CALC_DIMENSION_LEVEL_ERROR: Semantic calculated dimension can only be Row level or LOD level` on an inline `calculatedField` | Inline gateway formulas are row-level dimensions; an aggregate inside is rejected (production, 2026-10-25). | Use it row-level and group by it as a formula probe; put aggregates in a created calculated measure. |

## Locks

| Symptom | Cause | Fix |
|---|---|---|
| Writes rejected on an app model; `lockedActions: EDIT: [EDIT_LOCKED]` | App-owned model (`sourceCreation: Application`). | Do not edit it; create fields on an unlocked descendant and re-point visualizations. |
| `DATA_KIT_LOCKED` on edit or delete | Managed data-kit content. | Treat as read-only and build on top of it. The lock can be cleared with the Manage Capability Lock action (May 2026) when you own the change. |
| Looking for an API call to lock or unlock a model | None exists; `isLocked` and `lockedActions` are computed from capabilities on the SDM (a Data 360 engineer, Oct 2026). | Change the capability (Manage Capability Lock), not the flags. |
| App model shows `EDIT_LOCKED` but no `DELETE` lock | An app template's `SemanticModelUpsert` sets only `EDIT_LOCKED` unless `deleteLocked` is set (Oct 2026). | Do not delete an app model because the API allows it. |
| `PUT` of an inherited calculated field on an extension: `UNSUPPORTED_OPERATION_ON_BASE_DEFINITIONS`; `PATCH` not allowed (production, 2026-11-06) | Base definitions can't be overridden in a descendant, not even with the same apiName | Create a new field (`<name>_1`) and repoint what uses it, or, for a fast reporting layer, a standalone model |
| An app model's outcome field never returns its "Escalated" value (production, 2026-11-04) | Its condition reads step types on `SESSION_END` interactions, which have no messages, and the model joins steps through messages | See `../agentforce-toolkit/lessons/19-agent-analytics-app-model.md` |
| Dashboards on extension models lose fields overnight | An app update removed calculated fields from the app model; descendants inherit the deletion. | Recreate in the highest unlocked descendant (`runbook/locks-and-inheritance.md` section 3). |

## Conflicting guidance

| Topic | Current | Superseded | Source |
|---|---|---|---|
| `DATA_KIT_LOCKED` fix | Treat as read-only by default; the lock can be cleared with the Manage Capability Lock action (May 2026). | "Read-only; build on top of it." | May 2026 |
| Long model description | Over 255 characters may be rejected or silently truncated; read the model back (Jul 2026). | Rejection with `data value too large` described as the only outcome. | |
| Metric measure reference | `calculatedFieldApiName` for calculated measures, `tableFieldReference` for base measures (Jun 2026). | Only `calculatedFieldApiName`, with "create the calculated measure first" as the rule. | |
| Validate method | Try `POST`, fall back to `GET` on 405; a retail production org accepted only `GET` (October 2026). | "`POST .../validate`; `GET` returns 405" as the only behaviour (June to August 2026). | retail production build, 2026-10-22 |
| Moving a model between orgs | REST rebuild member by member is proven and verifiable (`runbook/moving-models.md`, sandbox, 2026-10-24). | "Package through Data Kits" as the only route (Sep 2026); kits still are the product route between home orgs, but drop model filters. | Sandbox measurement, 2026-10-24; |
| SDM tools on the hosted MCP | Listed (Oct 2026); see `runbook/mcp-and-api-surfaces.md`. | "No SDM family" on the hosted Data 360 MCP (July 2026). | |

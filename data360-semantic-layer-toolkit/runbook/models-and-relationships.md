# Models, data objects and relationships

Building a Data 360 semantic data model (SDM) on objects that already exist (DLOs, DMOs, Calculated Insights)
through the Connect REST API. All paths are under `/services/data/v66.0` (v64.0 to v67.0 behaved the same for
these calls) and take **no** `minorVersion` parameter.

## 1. Endpoints

| Operation | Method and path | Status |
|---|---|---|
| List models | `GET /ssot/semantic/models` | 200 |
| Read a model | `GET /ssot/semantic/models/{model}` (`?includeFields=false` for a lighter body) | 200 |
| Create a model with one anchor object | `POST /ssot/semantic/models` | 201 |
| Model-level update (label, description, flags) | `PATCH /ssot/semantic/models/{model}` (partial body, merged) | 200 |
| Validate | `POST /ssot/semantic/models/{model}/validate` (empty body); some orgs accept only `GET` and return 405 on `POST` (October 2026), so fall back to `GET` | 200 |
| Delete a model | `DELETE /ssot/semantic/models/{model}` | 204 |
| Add a data object | `POST .../{model}/data-objects` | 200 |
| Read / replace a data object | `GET` / `PUT .../{model}/data-objects/{object}` (PATCH returns 405) | 200 |
| Add a base dimension / measure | `POST .../data-objects/{object}/dimensions` / `.../measurements` | 201 |
| Replace a base field | `PUT .../data-objects/{object}/dimensions/{field}` (or `measurements`) | 200 |
| Create a relationship | `POST .../{model}/relationships` | 201 |
| Replace / delete a relationship | `PUT` / `DELETE .../{model}/relationships/{nameOrId}` (PATCH returns 405) | 200 / 204 |
| Logical views | `POST .../logical-views`; `GET` / `PUT` / `PATCH` / `DELETE .../logical-views/{name}`. The collection GET answers 405 (POST only, 2026-10-24); read views from the model GET | see section 7 |
| Parameters, groupings, model filters | `POST` / `GET .../parameters`, `.../groupings`, `.../model-filters`; `GET` / `PUT` / `DELETE .../{collection}/{name}` (PATCH 405) | `runbook/moving-models.md` |
| Dimension hierarchies | `POST` / `GET .../dimension-hierarchies` only: no member path, so no update or delete (2026-10-24) | `runbook/moving-models.md` |
| Clone, dependencies, permissions | `POST .../clone` (names the copy from the label, ignores `apiName`); `GET .../dependencies`; `GET /ssot/semantic/permissions` | 200 |
| Model-level replace | `PUT /ssot/semantic/models/{model}`: **a partial body deletes every member** (2026-10-24). Use PATCH | 200 |
| Register the model in a Tableau Next workspace | `POST /tableau/workspaces/{ws}/assets` with `{assetId: <model record id>, assetType: "SemanticModel", assetUsageType: "Referenced"}` | 201 |

The `{model}` path segment accepts the apiName or the record id (18 characters, prefix `2SM`). There is no bulk import: a model is rebuilt
entity by entity, so keep the build in an idempotent script (skip what exists) and keep a JSON export of the
model in git.

## 2. Create: one anchor, then one object per call

```json
POST /ssot/semantic/models
{
  "apiName": "Sales_SDM",
  "label": "Sales",
  "dataspace": "default",
  "semanticDataObjects": [
    {"apiName": "Sales_Order", "label": "Sales Order", "dataObjectName": "Sales_Order__dlm",
     "dataObjectType": "Dmo", "tableType": "Standard", "shouldIncludeAllFields": false}
  ]
}
```

- **Model apiName**: letters, digits and single underscores; starts with a letter; no trailing underscore; no
  `__`; up to 80 characters; unique in the org.
- **Source suffix and type must match**: `__dll` → `Dlo`, `__dlm` → `Dmo`, Calculated Insight → `Cio`. A bare
  name is rejected with `DMO/CI/DLO does not exist`. Prefer DMOs when they exist.
- **Create with a single object.** A create with many objects returned a generic timeout or "Unexpected error"
  and then appeared 10 to 30 seconds later; a retry then failed with `Unique constraint violated`. After a
  timeout, wait 30 seconds and list models before doing anything else.
- Add each further object with its own `POST .../data-objects` (same body shape as the anchor entry).

## 3. Field names: bind by hand for clean apiNames

With `shouldIncludeAllFields: true` the server binds every column and **suffixes every apiName with an
unpredictable number**, even without a collision (`first_name__c` becomes `first_name1`, `DataSource__c` becomes
`Data_Source58`). Visualizations and formulas built on those names break when the object is rebuilt.

Two ways to cope:

1. **Controlled names (recommended for anything that lasts).** Create objects with
   `shouldIncludeAllFields: false`, then bind each needed column with a caller-chosen apiName. A single-field add
   keeps the apiName verbatim:

   ```json
   POST .../data-objects/Sales_Order/dimensions
   {"apiName": "Order_Region", "label": "Region", "dataObjectFieldName": "Region__c",
    "dataType": "Text", "displayCategory": "Discrete", "description": "Sales region of the ordering account."}

   POST .../data-objects/Sales_Order/measurements
   {"apiName": "Net_Amount", "label": "Net Amount", "dataObjectFieldName": "NetAmount__c",
    "dataType": "Number", "aggregationType": "Sum", "decimalPlace": 2, "displayCategory": "Continuous"}
   ```

   Curating also keeps the model small: one service model was cut from 260 auto-bound case fields to 26 chosen
   ones, which made it readable for people and agents.
2. **Auto-bind, then resolve.** If you do auto-bind, read every stored apiName back from the model GET
   (`semanticDataObjects[].semanticDimensions[].apiName`, with `dataObjectFieldName` as the source column) and use
   it verbatim. Never construct a suffix.

**Always send `apiName`.** `apiName` is optional on data objects, base and calculated fields and relationships;
when it is omitted (or collides), the server generates one, sometimes ending in a fragment of the org id
(`<Name>_00D...`). Data objects in existing models have been seen with the same kind of suffix
(`MessagingSession_<orgIdFragment>`, July 2026). Read the stored apiName from the POST response or a GET before any other
artifact references it; formulas, relationships and metrics need the stored name.

Base measure aggregation: use `Sum` for numeric base measures and build every other aggregation (count,
distinct count, average, min, max) as a calculated measure. `Text` and `Boolean` base fields belong as dimensions.

Source column names can differ from the data dictionary (for example `ssot__EngagementDateTm__c`, not
`...DateTime__c`); check the DMO field list with `d360_metadata` or the DMO GET before binding.

## 4. Relationships

```json
POST .../{model}/relationships
{
  "apiName": "Sales_Order_to_Account",
  "label": "Sales Order : Account",
  "leftSemanticDefinitionApiName": "Sales_Order",
  "rightSemanticDefinitionApiName": "Account",
  "cardinality": "ManyToOne",
  "joinType": "Auto",
  "criteria": [
    {"joinOperator": "Equals",
     "leftFieldType": "TableField", "leftSemanticFieldApiName": "Order_Account_Id",
     "rightFieldType": "TableField", "rightSemanticFieldApiName": "Account_Id"}
  ]
}
```

Rules, each of which cost a failed call:

- **`criteria` is a native JSON array.** Not a string, not an object.
- **`label` is required** (it backs `MasterLabel`): without it, `Required fields are missing: [MasterLabel]`.
- **Join keys are semantic apiNames**, not source columns. `Order_Account_Id`, not `AccountId__c`; the source
  column gives `The field with API name (AccountId__c) used in the relationship (...) could not be found in the
  data object or logical view (...)`. Bind the key fields first.
- **`joinType: "Auto"` at model level.** `Inner` / `Left` joins are for relationships inside a logical view.
- **`cardinality`**: `ManyToOne` (fact to dimension, the usual case), `OneToMany`, `OneToOne`, `ManyToMany`,
  `Unspecified`.
- **Updates are full replacement with `PUT`**, sending every field again (`apiName`, `label`, both definitions,
  `cardinality`, `joinType`, `criteria`). `PATCH` returns
  `405 METHOD_NOT_ALLOWED (Allowed are DELETE, GET, HEAD, PUT)`.
- A good response contains `"isQueryable": "Queryable"`.
- A hand-rolled body using `operator` or `leftSemanticDefinitionFieldApiName` inside `criteria` is rejected; the
  keys are `joinOperator` and `leftSemanticFieldApiName` / `rightSemanticFieldApiName`.

**Validate the key before wiring it.** Count the overlap in SQL first: a correct key returns a large match count,
a wrong one returns 0.

```sql
SELECT COUNT(*) FROM "Sales_Order__dlm" o
JOIN "ssot__Account__dlm" a ON o."AccountId__c" = a."ssot__Id__c"
```

DLO columns are plain quoted names (`"Id__c"`); DMO columns carry the `ssot__` prefix for standard fields
(`"ssot__Id__c"`). Report the match rate: an identity bridge that resolves under a third of rows is a caveat
for the agent, not a detail.

## 5. Graph shape: fact trees, cycles and unrelated objects

- **One fact tree per measure.** A calculated measure whose expression touches objects in two disconnected parts
  of the graph fails validation with `Expression across multiple fact trees is not supported.` Deleting a
  relationship silently invalidates every measure that bridged it; the error appears only on the next
  `validate`. Run `POST .../validate` after every relationship delete.
- **No diamonds.** Two paths from one object to another are rejected as cyclic. Typical case: a feedback table
  reachable from two channel tables that both join to Case. Fixes: one copy of the child per path (an alias data
  object on the same DMO), or put the shared child inside a logical view per path (section 7).
- **Self-joins** work by adding the same DLO or DMO a second time under another apiName (for example `Case` and
  `Parent_Case`).
- **`queryUnrelatedDataObjects`** (model-level, set with PATCH): `Exception` (default, strict; a query across
  objects with no join path throws) or `Union` (permissive). Even with `Union`, some multi-hop or bridge-table
  paths hit the unimplemented "Smart Totals V2 Union path" and fail. Treat those as unsupported.
- **Reach every object from the hub in as few hops as possible**, and remove objects that are reachable only
  through a weak link (one contact table joined at 14 % coverage was dropped in favour of the 95 % path through
  Case).
- **Equality joins only.** Relationships cannot express "same user within the same hour". Pre-materialize such
  links in a Data Transform or Calculated Insight and join on the result.

## 6. Fan-out: measure it, do not assume it

Joining a fact to a table with several rows per key multiplies rows. Test each join that a measure crosses:

| Grouping | Row count | SUM(measure) |
|---|---|---|
| none (baseline) | N | S |
| a field on the fact | must be N | must be S |
| a field across the join | if > N, the join fans out | if != S, sums are wrong |

Findings from real models:

- A join can fan out **row counts** while sums stay correct (the extra rows carried null values). Count measures
  are then wrong when grouped by the multi-row column, score averages are not.
- A reference table loaded twice (every row duplicated) must never be aggregated through.
- **A lookup table with a few duplicate keys** (production, 2026-10-27): CRM Product2 used as a material-group lookup
  held three codes twice (two identical discount records, one code mis-coded on a second record). A logical-view filter
  cannot drop them (only `Equals` and `IsNotEmpty`, no "not like"). Build a clean dimension instead: a batch DCSQL
  transform with `GROUP BY <key>` that picks the attribute from the preferred record
  (`COALESCE(MIN(CASE WHEN <preferred> THEN col END), MIN(col))`), map its output to a custom DMO, join the fact to
  that DMO and keep the raw object out of the model. Check: totals grouped by the new dimension equal the ungrouped
  total exactly.
- When a hub such as Case gains new spokes (survey, email, messaging), switch hub counts from `COUNT([Id])` to
  `COUNTD([Id])` so they stay correct.
- **Many-to-many with a validity window** (dated exchange rates): join `Sales` to `Currency_Rate` on currency
  (`ManyToMany`), then keep only the matching period inside the measure. See `calculated-fields.md`,   "Dated
  currency conversion". The result matched SQL on the raw data within floating-point rounding (October 2026).

**Agentforce session telemetry (STDM) fans out on its own** (production, 2026-10-25):

- `ssot__AiAgentSessionParticipant__dlm` holds one row per **message**, not per participant: about 10 agent and 5
  user rows per session, each with its own Id. Joining sessions to participants on the session id multiplies rows.
  `SessionOwnerId` on the session and turn was `NOT_SET`, so it cannot replace the participant join.
- Join on **session id plus start timestamp** (`Session.StartTimestamp = Participant.StartTimestamp`, two
  `Equals` criteria) inside a logical view whose members filter the role (`USER`, `AGENT`). That gave exactly one
  user and one agent row for 95 % of sessions and never more than one; the rest have no matching first message.
- Turns (`ssot__AiAgentInteraction__dlm`) and steps (`ssot__AiAgentInteractionStep__dlm`) contained duplicate
  rows (about 4 % and 8 %). Count with `COUNTD` on the Id; take durations as `AVG` times a distinct count, not
  `SUM`.
- Text columns hold `NOT_SET` instead of NULL for missing values (error message, owner), and action output is
  HTML-escaped JSON (`&quot;`).

## 7. Logical views

A logical view groups several data objects with internal relationships (which may be `Inner` or `Left`) and row
filters into one queryable unit, joined to the rest of the model like a single object. Salesforce's own
analytics data kits use this pattern.

When it helps: embedding the same child DMO (feedback, generation, user) under a fresh alias inside each channel
view removed a false cycle and made both channels symmetric; using `Left` internal joins kept every parent row
when optional children were added.

Authoring over REST (July 2026) works but is undocumented and has no MCP tools:

- Start from a `GET .../logical-views/{name}` of an existing view and copy its shape (top-level `apiName`,
  `label`, `semanticViewTypeEnum: "HardJoin"`, `tableType: "Standard"`, `filters`, `semanticDataObjects[]`,
  `semanticRelationships[]`, `semanticUnions: []`). Template: `templates/logical_view.json`.
- Object filters use `operator` with `Equals` or `IsNotEmpty` (`EqualTo` and `EQ` are rejected) plus a
  `filterLogic` such as `"1"`; relationships inside use `joinOperator`. Two names for the same idea in one body.
- Missing nested fields (a `label` on an inner data object, or `filterLogic` next to `filters`) produce a 500
  `element cannot be mapped to a null key` that does not say which field is missing.
- Restore a whole view with `PUT .../logical-views/{name}` and the saved body.
- Calculated fields still live at model level, not on the view.

Confirmed and new (Aug to Sep 2026):

- `PATCH` and `PUT` on `/ssot/semantic/models/{model}/logical-views` work, and they are the way around the UI's
  limit of 9 fields in a logical view (2026-08-17).
- The API enforces unique field names inside one logical view. Rename duplicates (for example two `Name` fields
  from different members) before the write (2026-09-28).
- A custom-SQL logical view created through the API now has to list the data objects its SQL references
  (2026-08-13).

## 8. Reading a model back

- The model GET nests content under `semanticDataObjects` (each with `semanticDimensions` and
  `semanticMeasurements`), `semanticRelationships` and `semanticLogicalViews`, not under `objects` / `dimensions`.
- On some models the bare model GET returned **empty** `calculatedDimensions`, `calculatedMeasurements` and
  `metrics` (August 2026). Fetch `.../calculated-dimensions`, `.../calculated-measurements` and `.../metrics`
  separately. Their envelopes differ: the calculated collections return `{"items": [...]}`, metrics return
  `{"metrics": [...]}`.
- Back up all of these before any destructive change; `templates/` has no import format because none exists.

## Conflicting guidance

| Topic | Recommended | Other guidance | When the other side applies |
|---|---|---|---|
| Data-object body | `dataObjectName` + `dataObjectType` (`Dlo` / `Dmo` / `Cio`) + `tableType` + `shouldIncludeAllFields` (live on v64 to v67). | One reference uses `dataModelObjectName`. | Not observed working; do not use. |
| Creating a model with many objects | Section 2: one anchor, then incremental, for hand-built models. | A single POST carrying the whole model created a 20-object model in 15 s (sandbox, 2026-10-24); the Tableau Semantics IDE extension clones this way. | Use the single POST to copy an existing model (`moving-models.md`), then POST hierarchies and model filters, which it drops. Fall back to incremental if it times out. |
| Calculated Insight suffix | Read the CI's table name from the CI or the metadata API and use it as `dataObjectName` with `dataObjectType: "Cio"`. | The vendor skill documents `__dlc`; a live August 2026 build used the `__cio` name. | Both appear; the right one is whatever name the CI's table carries in that org. |
| Relationship `joinType` | `Auto` at model level. | One reference lists `Inner`, `LeftOuter`, `RightOuter`, `FullOuter`. | Inside logical views (`Inner`, `Left` observed). |
| Relationship `criteria` operators and field types | `joinOperator: "Equals"` with `TableField` on both sides; the only combination used live (June to October 2026). | One reference (July 2026) lists `NotEquals`, `GreaterThan` and other operators, and `CalculatedField` as a field type. | Not observed working. Try them only on a copy of the model and confirm `isQueryable`; pre-materialize non-equality links instead (section 5). |
| Data-object update | GET, change, `PUT` the complete body; `PATCH` returned `405` (June to August 2026). | One reference (July 2026) says `PATCH .../data-objects/{name}` updates `label` and `description` partially. | Not observed working; use PUT. |
| Logical views over REST | Possible; clone the shape from an existing view (July 2026). Confirmed (Aug 2026): `PATCH` / `PUT` on `.../logical-views` works and gets around the UI's 9-field limit. | The vendor skill (June 2026) says logical views are UI-only with no REST create surface. | If a POST is refused in your org, build the view in the UI and manage only the rest by REST. |
| Base measure aggregations | `Sum` for base measures; everything else as calculated measures. | The vendor allow-list accepts `Avg`, `Count`, `CountDistinct`, `Min`, `Max` on numeric base measures; one build saw both `Avg` and `Average` rejected on a base measure. | Try a non-Sum base measure only if you can verify it in a query immediately. |

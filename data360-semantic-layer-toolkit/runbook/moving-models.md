# Moving a semantic model between orgs over REST

How to copy a semantic data model (SDM) from one org to another through the Connect REST API, and the full
endpoint matrix it relies on. Measured on two Data 360 sandboxes on 2026-10-24: a 20-object production-style
model (188 writes) and a probe model that used every member kind (162 of 162 checks).

Reference implementation: `d360-rest/sdm_copy.py` (the copy) and `d360-rest/sdm_probe.py` (the endpoint test) in the D360 DevOps project, which is not part of this repository.

## 1. Which route

| Route | Use when | Watch out |
|---|---|---|
| Data kit | You need the product-supported route between home orgs (Sep 2026) | Model filters do not migrate (Jun 2026); a deploy into an org that already has the model fails on the update (Sep 2026) |
| REST rebuild (this runbook) | You script deployments, or need a verifiable, re-runnable copy | Bins and field overrides cannot be carried (section 4). Not for Companion orgs |
| Metadata API | Never | There is no `SemanticModel` type |

## 2. Order of writes

**First choice: one call.** `POST /ssot/semantic/models` with the whole model in the body: every member
collection, the model settings, and `baseModels` for an extension model. This is how the Tableau Semantics IDE
extension (v0.0.24) clones a model. A 20-object model with 41 members took 15 s in one call, against 188 calls and
about 200 s member by member (sandbox, 2026-10-24). The single call **drops dimension hierarchies and model
filters**: it returns 200 without them. So POST those two through their own endpoints afterwards (steps 8 and 9),
then PATCH the settings and validate.

**Fallback: member by member**, if the single call fails or times out. Wait 30 s and list the models first: a timed-out
create can still appear. There is no import endpoint, so the model is rebuilt one member per call, skipping any
member the target already has; re-running a copy that stopped half way finishes it.

1. `POST /ssot/semantic/models` with **one** anchor data object (`shouldIncludeAllFields: false`). An extension
   model also sends `baseModels: [{"apiName": "<BASE>"}]`, and can be created with no data objects.
2. `POST .../data-objects`, one per object.
3. `POST .../data-objects/{object}/dimensions` and `.../measurements`, one per field.
4. `POST .../logical-views`. These go **before** relationships: a model-level relationship can join into a view, and
   if the view is not there yet the relationship fails with "Semantic entity (`<VIEW>`) doesn't exist".
5. `POST .../relationships`.
6. `POST .../parameters`, before the calculated fields that read them (`[Parameters].[<NAME>]`).
7. `POST .../calculated-dimensions` and `.../calculated-measurements`, each after the calculated fields its
   expression reads.
8. `POST .../dimension-hierarchies`, after the calculated dimensions its levels name.
9. `POST .../groupings`, then `POST .../model-filters`.
10. `POST .../metrics`.
11. `PATCH /ssot/semantic/models/{model}` with the model settings (`label`, `description`, `agentEnabled`,
    `queryUnrelatedDataObjects`, `businessPreferences`, `currency`, `categories`).
12. `POST .../validate` (fall back to `GET` on 405).

**Never `PUT` the model** (section 5).

## 3. Turning a GET into POST bodies

- **Unescape every string.** Expressions, descriptions and labels come back HTML-escaped (`&#39;` for an
  apostrophe). Posting them as they are stores the escaped text, and an escaped expression no longer parses.
- **Strip** `id`, `createdBy`, `createdDate`, `lastModifiedBy`, `lastModifiedDate`, every `*Url`, `isQueryable`,
  `overriddenProperties`, `logicalViewId` (inside a view's objects), `cacheKey`, `dependencies`, `unmapped`,
  `isSystemDefinition`. On the 188-write test no other key needed stripping.
- **Force `shouldIncludeAllFields: false`** and post the fields one by one with their apiNames. `true` re-binds every
  column under a numbered apiName that formulas, relationships and metrics cannot find.
- **Write only a model's own members.** In an extension model, a member that carries `baseModelApiName` is
  inherited from the base and appears in the target as soon as the base does.
- **Read the calculated fields, metrics, parameters, groupings, hierarchies and filters from their own collections.**
  The bare model GET has come back with some of them empty. Envelopes: `{"items": [...]}` for most,
  `{"groupings": [...]}` for groupings, `{"metrics": [...]}` for metrics. Read logical views off the model GET
  (`semanticLogicalViews`), because `GET .../logical-views` answers 405.
- A data object whose source object the target does not have can be re-pointed to another one, but only if that
  object has every column the model binds. Check the columns first (`SELECT * FROM "<OBJECT>" LIMIT 1`, then read
  `metadata`); a missing column means the copy must stop, not skip the field.

## 4. What cannot be copied

| Member | Why | What to do |
|---|---|---|
| Bin grouping | The REST layer stores `configuration: {}` whatever `binDimension` you send (17 shapes tried). The body it returns is refused on create ("configuration for grouping type binDimension is missing value Bin"). Worse: while such a bin exists, **every query on the model fails** ("Semantic Grouping `<NAME>` of type Bin must have a binDimension"), although `validate` returns `isValid: true` | Refuse the copy and name the bin. Create bins in the UI |
| Field override (`fieldsOverrides`) | Addresses the base member by record id (`entityId`), which differs in every org | Refuse the copy; recreate the override in the target |
| App-owned or locked model (`sourceCreation: Application`, `lockedActions`) | The app provisions its own copy in each org | Install or upgrade the app in the target |

## 5. Endpoint matrix

All under `/services/data/v66.0/ssot/semantic/models/{model}`.

| Member | Create | List | Get one | Update | Delete |
|---|---|---|---|---|---|
| Model | `POST /ssot/semantic/models` (one call can carry every member except hierarchies and model filters) | `GET /ssot/semantic/models` | `GET` | `PATCH` merges and touches no member. **`PUT` replaces the model with the body**: it deletes any member the body leaves out, and deletes every hierarchy and model filter even when the body includes them | `DELETE` |
| Data object, base dimension, base measurement | `POST` | `GET` | `GET` | `PUT` full body (`PATCH` 405) | `DELETE` |
| Relationship | `POST` | `GET` | `GET` | `PUT` (`PATCH` 405) | `DELETE` |
| Logical view | `POST` | **`GET` 405 (POST only)**; read from the model GET | `GET` | `PUT` and `PATCH` (merge) | `DELETE` |
| Parameter | `POST .../parameters` | `GET` `{"items"}` | `GET` | `PUT` (`PATCH` 405) | `DELETE` |
| Calculated dimension or measurement | `POST` | `GET` `{"items"}` | `GET` | `PUT` (`PATCH` 405) | `DELETE` |
| Dimension hierarchy | `POST .../dimension-hierarchies` | `GET` `{"items"}` | **none** (404 by name or id) | **none** (collection allows GET, HEAD, POST) | **none**: it goes with its model |
| Grouping | `POST .../groupings` | `GET` `{"groupings"}` | `GET` | `PUT` (`PATCH` 405) | `DELETE` |
| Model filter | `POST .../model-filters` (an empty body creates `Model_Filter`) | `GET` `{"items"}` | `GET` | `PUT` (`PATCH` 405) | `DELETE` |
| Metric | `POST` | `GET` `{"metrics"}` | `GET` | `PUT` full body (`PATCH` 405) | `DELETE` |

Other calls: `POST .../clone` (answers with a model whose apiName is built from the source's **label** plus a
counter, for example `My_Model_1`, whatever `apiName` you send); `GET .../dependencies` (`{"item": [...]}`);
`GET /ssot/semantic/permissions`; `POST /semantic-engine/gateway` for queries.

## 6. Member bodies the docs do not spell out

```json
POST .../parameters
{"apiName": "<NAME>", "label": "<LABEL>", "type": "All", "dataType": "Number", "defaultValue": "2"}

{"apiName": "<NAME>", "label": "<LABEL>", "type": "List", "dataType": "Text", "defaultValue": "North",
 "allowedValues": [{"value": "N", "displayName": "North"}, {"value": "S", "displayName": "South"}]}

{"apiName": "<NAME>", "label": "<LABEL>", "type": "Range", "dataType": "Number", "defaultValue": "10",
 "minValue": "0", "maxValue": "100", "stepSize": "10"}
```

- `type`: `All`, `List`, `Range`. `dataType`: Text, Date, DateTime, Number, Percentage, Boolean, Url, PhoneNumber
  (Authoring API entities doc).
- A `List` parameter's `defaultValue` must be one of the **display names**. The raw value is refused with "Make
  sure that the default value is in the list".

```json
POST .../dimension-hierarchies
{"apiName": "<NAME>", "label": "<LABEL>", "levels": [
  {"definitionType": "CalculatedDimension", "definitionApiName": "<CALC_DIM_1>", "position": 0},
  {"definitionType": "CalculatedDimension", "definitionApiName": "<CALC_DIM_2>", "position": 1}]}
```

Levels are strict (an unknown key is rejected). `position` must be unique. `CalculatedMeasurement` is refused as a
level type; no other base-field type was accepted in the values tried.

```json
POST .../groupings
{"apiName": "<NAME>", "label": "<LABEL>", "type": "Group",
 "fieldReference": {"tableFieldReference": {"tableApiName": "<OBJECT>", "fieldApiName": "<FIELD>"}},
 "configuration": {"groupDimension": {"groups": [{"name": "<GROUP>", "values": ["<V1>", "<V2>"]}]}}}

POST .../model-filters
{"apiName": "<NAME>", "label": "<LABEL>", "filterLogic": "1",
 "filters": [{"fieldName": "<OBJECT>.<FIELD>", "operator": "IsNotEmpty"}]}
```

`type` for a grouping is `Group` or `Bin` (bins: section 4).

```json
POST /ssot/semantic/models    (extension model)
{"apiName": "<NAME>", "label": "<LABEL>", "dataspace": "default",
 "baseModels": [{"apiName": "<BASE_MODEL>"}], "semanticDataObjects": []}
```

## 7. Repairing drift in a model the target already has

Do it member by member, never with a model `PUT`:

1. POST each member the target lacks, in the section 2 order.
2. PUT each member that exists on both sides and differs, at its own path, with its complete body, unescaped.
   A data object is PUT carrying the fields the target has now, so replacing the object cannot drop a field; a
   differing field is PUT at `.../data-objects/{object}/dimensions/{field}` (or `measurements`).
3. PATCH the model settings.
4. Leave alone any member only the target has.
5. A changed dimension hierarchy cannot be repaired: it has no member path, and the only call that rewrites one, a
   model PUT, deletes every hierarchy and filter in the model. Change it in the UI.

A member PUT and a model PATCH leave hierarchies and model filters untouched (checked directly, 2026-10-24). The
model keeps its record id, which Tableau Next dashboards and visualizations bind to; a delete and recreate would
lose it. Measured: three drifts (an edited description, a deleted metric, a target-only measure) were repaired in 2
writes and 3 s, and the target-only measure was left in place.

**The Tableau Semantics IDE extension.** Its *Deploy* (Retrieve → edit JSON → Deploy) sends one `PUT` of the whole
model. Every deploy from the extension therefore deletes the model's hierarchies and model filters. Its user guide
also says missing entity files are treated as empty, so deploying a folder without, say, `metrics.json` deletes
every metric. Its *Clone* sends one model POST, which drops hierarchies and filters too. The server's own
`POST .../clone` keeps them. Use the extension for reading, ERD, compare and query testing; re-add hierarchies and
filters after any deploy from it, or deploy member by member instead (source: extension v0.0.24 code and user
guide, measured on a sandbox 2026-10-24).

## 8. Verifying a copy

1. `validate` returns `isValid: true`. Read `validation.validationErrors`: a model filter plus any object or view that
   is not joined to the rest gives `MODEL_GRAPH_DISCONNECTED`, and every query on the model then fails.
2. Compare source and target member by member, after stripping the read-only keys, unescaping, and sorting every
   list on `apiName`. A copy should show 0 differences.
3. Plan the copy again: it should find 0 members to write.
4. Query some measures in the target and compare them with SQL on the same org. Include one formula that read an
   escaped string literal, and one measure on any re-pointed object.

## Conflicting guidance

| Topic | Recommended | Other guidance | When the other side applies |
|---|---|---|---|
| Moving a model | REST rebuild (this runbook) for scripted, verifiable deployments (2026-10-24) | Data kits are the product route between home orgs (Sep 2026) | When you need the supported packaging route and the model has no model filters |
| Model update | `PATCH` the model; `PUT` single members (section 7) | The Patch Semantic Model doc compares PATCH with "the PUT method", and the Tableau Semantics IDE extension deploys with a complete model `PUT` | A complete model PUT does update members in place, but it deletes every hierarchy and model filter (2026-10-24). Use it only for a model with neither, and re-check them afterwards |
| Creating a model | One `POST` with every member, then hierarchies and model filters separately (section 2) | `models-and-relationships.md` section 2: create with one anchor object, because a many-object create timed out | Keep the anchor-and-incremental route as the fallback when the single call times out |

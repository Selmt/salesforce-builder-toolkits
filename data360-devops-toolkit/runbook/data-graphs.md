# Data graphs: create, copy, recreate

Proven August 2026 on three orgs. Build a data graph with `POST /ssot/data-graphs`. Do not create one through a data
kit: phase 1 of a data graph kit reported `9/9 components, 0 errors` while zero graphs existed, phase 2 refused all
four with `DataKit Job Failed due to Internal Error`, and the same graphs went in by direct POST in minutes because the
direct API names the missing object. This had not improved by October 2026: data graph kit deploys were reported failing in large numbers, with an open issue and no fix shipped. If a graph did
come from a kit, its API name carries the data space as a prefix (since Aug 2026, per a data graph product team).

## 1. Before creating

1. Name the source and target orgs explicitly.
2. Confirm every node object exists in the target: DMOs, bridge DMOs (`UnifiedLink*`), derived unified DMOs
   (`Unified*`, produced by identity resolution), and every calculated insight (`*__cio`) used as a `CALCULATED` node.
   A graph does not create any of them. **Create CIs before graphs.**
3. If any node selects a `KQ_` column, confirm the column exists on the DMO (see
   `field-fidelity-and-key-qualifiers.md`). Otherwise: `Field not found for the field api name: KQ_<field>__c`.
4. List what is there: `GET /ssot/data-graphs/metadata`. Rows are under `dataGraphMetadata`, keyed on
   `developerName`. `GET /ssot/data-graphs` (no name) answers `INTERNAL_ERROR: Empty Data Graph Name` on every org;
   that is a wrong path, not a missing capability.

## 2. Copy a graph that already works (default)

1. `GET /ssot/data-graphs/{name}` from the source. Archive the raw response.
2. Convert the read shape to the write shape (`scripts/data_graph_to_input.py` does this):
   - Strip top-level server state and source identity: `id, eTag, weakEtag, createdBy, createdDate, modifiedBy,
     modifiedDate, kind, version, status, lastRunStatus, idDmoName, idDmoLabel, valuesDmoName, valuesDmoLabel,
     dayZeroMappingDevName, dayZeroTransformDevName, incrementalMappingDevName, incrementalTransformDevName,
     primaryObjectLabel`.
   - On every node strip `id, eTag, weakEtag, fragmentDMOName, fragmentDMOLabel, projectedName, categoryDevName`.
   - On every field strip `id, eTag, weakEtag, name, sourceFieldLabel, fieldRoles`.
   - The parser may still name more (`extendedProperties`, `dependency`, `relatedSegments`, `fieldLabel`,
     `parentFieldLabel`). Strip what it names and resend; do not guess ahead. A body took ten iterations once.
   - Restore enum casing: node `type` `standard/bridge/derived/calculated` → upper case; top-level `type` `none` →
     `NONE`; `usageTag` → `NONE`/`KEY_QUALIFIER`; `ciFieldType` → `DIMENSION`/`MEASURE`; `sortOrder` → `ASC`/`DESC`;
     `timeGranularity` → **title case** `Minute, Hour, Day, Week, Month, Year`.
   - HTML-unescape any string that came back escaped.
3. `POST /ssot/data-graphs` to the target. Skip if the name already exists.
4. On `Value does not match expected type at [line:1, column:N]`: print the JSON around offset N; it is an enum
   casing you missed.

`devName` on fields is per-org with a random 8-character suffix (`<Graph>_<Node>_AbCd1234`). A copy may send it (the
conversion that created the working graphs did); a brand-new graph should omit it so the target mints its own. Never
treat a suffix change as drift.

## 3. Author a new graph

Template: `templates/data-graph-post.json`. Required:

- `name`, `label`, `dataspaceName` (usually `default`).
- `primaryObjectName` equal to the root `sourceObject.name`.
- `type` upper case (`NONE` for a normal graph).
- `sourceObject` tree; each node has `name`, `type`, `fields`, `relatedObjects`, and `path` on every non-root node.
- `fullRefreshConfig.schedule` with `frequency` and title-case `timeGranularity`. Send `fullRefreshConfig`,
  `incrementalRefreshConfig` and `dataspaceName` even though the input schema omits them; the spec's own example has
  them and dropping them silently loses the schedule.

Optional and per-element rules:

- Top level: `label` defaults to `name` when absent; `description` optional; `incrementalRefreshConfig` is
  `{"enabled": false}` when incremental refresh is off.
- Node: `jsonPath` is the path from the root (`$.<Node>` or `$.<Parent>.<Node>`); `recencyCriteria` and
  `topKFilterCriteria` are optional and left out when unused.
- Field: `isDGRootKeyField: true` on the root key only; `isProjected` marks the columns the consumer receives;
  `keyQualifierName` only on a column that is the key qualifier (`usageTag: KEY_QUALIFIER`); `ciFieldType` only on
  `CALCULATED` nodes.
- Project the columns the consumer needs, copied from the source GET; the template's short field list shows the shape,
  not a working graph.

`path` is the join: `parentFieldName` lives on the parent node, `fieldName` on this node. Tree nesting is not the
foreign-key direction; on some hops the child holds the primary key and the relationship is registered on the parent.

Typical unified-profile shape: root `Unified<Individual>__dlm` (`DERIVED`) → `UnifiedLink<Individual>__dlm`
(`BRIDGE`, `ssot__Id__c` → `UnifiedRecordId__c`) → `ssot__Individual__dlm` (`STANDARD`, `SourceRecordId__c` →
`ssot__Id__c`). A `CALCULATED` node points at an insight, joined for example `ssot__Id__c` → `UnifiedIndividualId__c`.

Constraints that bite (from product documentation and field reports, Oct 2026): real-time data graphs need the parent
DMO's primary key in each join; batch graphs allow at most 25 non-primary-key relationships per graph.

## 4. After the POST

- Always read the graph back after the POST, not only after a kit. In one August 2026 case `POST /ssot/data-graphs`
  itself failed with no error in some orgs.
- The create takes 80–120 s and returns `status=creating`. Status then moves `Inprogress` → `Ready`.
- `GET /ssot/data-graphs/{name}` reports `ready` (lower case); the metadata list reports `Ready`. Compare
  case-insensitively. In-flight values: `creating, inprogress, in_progress, processing, updating`.
- Metadata list shows it but `GET .../{name}` fails: present, condition unknown. Not absent, not ready.

Comparing graphs across orgs: drop `devName`, fragment and id/value DMO names; sort fields by `sourceFieldName`.

A graph that is Ready refreshes on its `fullRefreshConfig` schedule. To ask for a refresh now, the spec has `POST
/ssot/data-graphs/{name}/actions/refresh` (spec; not exercised by this toolkit).

Findings from a retail production org (October 2026), batch graph rooted on `ssot__Individual__dlm`
(27M rows) with three related levels:

- **The first full build starts by itself after the create**, even with a 30-day schedule. Lookups answered `404 No
  Matching DataGraphs found` for at least 6 minutes and returned data the next morning. `lastRunStatus` stayed `None`
  after the build, so test with a lookup (`GET /ssot/data-graphs/data/{name}/{rootKey}`), not with `lastRunStatus`.
- **Refresh schedule:** `{"frequency": 1, "timeGranularity": "Month"}` is refused with `Specify a valid refresh schedule
  value`; `{"frequency": 30, "timeGranularity": "Day"}` is accepted (stored as `day`).
- **The platform adds `KQ_Id__c`** as a projected field on every node.
- **Filters do not reduce consumption.** For DMOs of type Profile or Other, all rows are processed to build the graph
  regardless of filters or record limits; Engagement DMOs process all rows in the selected time window (per the product team).
  There is no root filter in the API. To make a graph cheaper, root it on a smaller object, for example the Unified
  Individual of an identity resolution ruleset with a source filter.

## 5. Errors, read literally

| Response | Meaning |
|---|---|
| `Unrecognized field "X"` | Read-only property. Strip `X` everywhere and resend |
| `Value does not match expected type at column N` | Enum casing |
| `INVALID_API_INPUT: Unable to create Data Graph. Try again later.` | **Not transient.** A node names an object (DMO or CI) the target lacks. Same sentence for both |
| `INVALID_API_INPUT: Field not found for the field api name: KQ_<field>__c` | `KQ_` column absent on that DMO |
| `INTERNAL_ERROR: Unable to delete Data Graph. Try again later.` | **Not transient.** Something references the graph; the API does not say what |

## 6. Changing an existing graph (recreate)

No edit endpoint for an existing graph was documented in October 2026.
Until it is documented and answers in your org, there is no PATCH or PUT you can rely on: object tree, joins, primary
object and type change only by delete and create. Once it is available, test it on a rehearsal org (read back the
whole definition and the graph's consumers afterwards) before replacing the recreate below. The earlier statement
"there is no PATCH or PUT for a graph" is kept in the README under "Conflicting guidance", conflict 6.

The delete drops the graph version and anything bound to it, and the graph is absent until the new one is Ready. Run
it only behind an explicit flag, read-first, with a rollback of the old definition if the new body is rejected.

**Find the consumers first.** The delete error never names them; this does:

```
GET /services/data/v66.0/ssot/data-kits/ANYKIT/components/<GRAPH_NAME>/dependencies?componentType=DataGraph
```

The kit name in the path is ignored, so it works org-wide. It returns consumers as labels. It is the only dependency
oracle the platform has, and it covers identity resolution, CIs, data graphs and segments; for DMOs, DLOs and
transforms it fails or returns nothing useful (Aug 2026).

Consumers met, and how to clear each (Aug 2026):

| Consumer | Clear it by | Do not |
|---|---|---|
| CMS email content (`*--sfdc_cms__email`) whose body names the graph | **Unpublish.** The body still names the graph by API name, so a same-name recreate rebinds on republish | Delete a variant: it tombstones the content key and leaves phantom managed-content rows |
| Journey flow versions referencing the graph | **Delete the flow version** (Tooling API) after backing it up; redeploy from source afterwards | Rely on deactivation: Active, Draft and Obsolete versions all keep the reference |

A variant on the content step, used on the first recreate of this kind (Aug 2026): unpublish the variant, point the
**same** variant's `dataGraphApiName` at a parking graph (any Ready graph that is not being recreated), recreate the
real graph, then point the variant back and republish. Use it when unpublishing alone does not release the delete,
or when the content must keep a valid binding throughout. Never delete the variant in either route.

Clear flows **before** content: one email refused to unpublish (`INVALID_API_INPUT — one or more records depend on
it`) until its flow version was gone.

Sequence:

1. Back up the graph definition, every content variant body and every flow version.
2. Unpublish content; delete flow versions (destructive to the journey; a person approves). A script that automates
   the sequence should refuse the flow-version delete unless a separate explicit flag (for example
   `--allow-flow-delete`) is passed, on top of the recreate flag.
3. `DELETE /ssot/data-graphs/{name}`; wait until it reads absent.
4. `POST` the new definition; wait for `Ready`.
5. Republish content (it rebinds by name); redeploy the flow versions from source.

**CI nodes bind by API name.** If an upstream CI is recreated with the same dimension and measure aliases, the graph
keeps resolving it. If aliases change, the `CALCULATED` node breaks and the graph must be recreated after the CI.
When a CI and a graph are both recreated, recreate the CI first: the graph create fails with "Unable to create Data
Graph" while the CI is missing.

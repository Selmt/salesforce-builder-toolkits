# Connect API catalog for org-to-org migration

The generic reference for moving Data 360 runtime objects between orgs: which API to use, where the spec lives, the
`/ssot/metadata` inventory call, the full deployment order, how to derive dependency edges, stream, landing object and
transform payloads, the type vocabularies, data kit metadata types, and the errors met building these bodies.

Provenance: consolidated in October 2026 from a general cross-org migration skill (2025–2026, several orgs) and
checked against the Connect REST spec (v66.0–67.0). Where this toolkit's own live tests say something more precise,
the other runbooks win and are named. Items marked "(spec)" are from the OpenAPI document and were not exercised by
this toolkit.

## 1. Which API

| API | Path | Use for |
|---|---|---|
| **Connect REST** | `/services/data/v{ver}/ssot/*` (through the Salesforce Platform) | Every create, update, delete and inventory of runtime objects: connections, streams, DLOs, DMOs, mappings, relationships, transforms, identity resolution, CIs, data graphs, segments, activations, data actions |
| Direct / tenant API | the Data 360 tenant endpoint | Faster reads; writes only through the Ingestion API. Not used for migration |
| Metadata API | `sf project retrieve/deploy`, `sf org list metadata` | Data kit definitions and templates, flows, packaging, Git source of truth. **Not** a substitute for stream CRUD, and not for teardown (`teardown.md` §1) |
| Tooling API / SOQL | `/services/data/v{ver}/tooling/query`, `/query` | Populations no `/ssot/` listing serves fully (`MktDataModelObject`, `DataStream`), flow versions |

Data Cloud was renamed Data 360 in October 2025; the `/ssot/*` paths did not change.

Every request: `Authorization: Bearer <token>`; `Content-Type: application/json` on POST, PATCH and PUT.

## 2. Spec, docs and Postman

| Resource | Where |
|---|---|
| OpenAPI YAML (about 54,000 lines, `openapi: 3.0.0`) | https://developer.salesforce.com/static/datacloud/connectapi/spec/cdp-connect-api-Swagger.yaml. Downloads in a browser session; `curl` without cookies often answers 404. A copy and an endpoint index live in `../data360-reference/connect-api/` |
| Interactive reference | https://developer.salesforce.com/docs/data/connectapi/references/spec |
| Data kit deploy payloads (every `components[].type` / `config` shape) | https://developer.salesforce.com/docs/data/connectapi/guide/deploy-data-kit-payloads.html |
| Deploy Data Kit Components flow | https://developer.salesforce.com/docs/data/data-cloud-dev/guide/dc-deploy_data_kit_components.html |
| Which API to use when | https://developer.salesforce.com/docs/platform/data-cloud-dev/guide/dc-dev-overview.html |
| Data types | https://help.salesforce.com/s/articleView?id=data.c360_a_data_types.htm&type=5 |
| Postman collection | Salesforce Developers workspace on Postman, "Data Cloud Connect REST API"; setup guide https://developer.salesforce.com/docs/platform/connectapi/guide/set-up-the-collection.html |

Keep a local copy of the YAML: resolve `$ref`s from it and copy request bodies from `#/components/examples/`
verbatim (for example `post-DMO-input-example`, `post-DMO-mapping-input-example`, `deploy-crm-bundle-data-kit-input`,
`deploy-dlo-data-kit-input`, `deploy-batch-data-transform-data-kit-input`). Where the spec and live behaviour differ,
`GOTCHAS.md` ("Write shape") records it; the spec is a starting point, not the verdict.

Postman, if you use it: import the collection and an environment holding `clientId`, `clientSecret` (or `privateKey`
for JWT) and `instanceUrl`; one environment per org; duplicate the environment to switch org. Never commit an
environment file with values in it.

## 3. Endpoint groups

| Group | Endpoints |
|---|---|
| Connections | `/ssot/connections?connectorType=<type>` (type is required, `GOTCHAS.md`), `.../{id}`, `.../{id}/objects`, `.../{id}/objects/{Object}/fields` (POST `{}`), `.../{id}/schema` (PUT) |
| Data streams | `/ssot/data-streams`, `.../{name}` (`?includeMappings=true`), `.../{name}/actions/run` |
| Data lake objects | `/ssot/data-lake-objects`, `.../{name}` |
| Data model objects | `/ssot/data-model-objects`, `.../{name}`, `.../{name}/relationships` (see `dmo-mapping.md`) |
| DMO mappings | `/ssot/data-model-object-mappings`, `.../{map}`, `.../{map}/field-mappings`, `.../{map}/field-mappings/{fieldMap}` |
| Transforms | `/ssot/data-transforms`, `.../{name}` (`?filterGroup=Big`), `.../{name}/actions/run`, `.../actions/refresh-status`, `.../schedule`, `.../run-history`; `/ssot/data-transforms-validation` |
| Inventory | `/ssot/metadata`, `/ssot/metadata-entities` |
| Identity resolution | `/ssot/identity-resolutions`, `.../{name}/actions/run-now` |
| Calculated insights | `/ssot/calculated-insights`, `.../{apiName}/actions/run` |
| Data graphs | `/ssot/data-graphs` (POST), `.../metadata` (list), `.../{name}`, `.../{name}/actions/refresh` (spec) |
| Segments | `/ssot/segments`, `.../{id}/actions/publish`, `.../members` |
| Activations | `/ssot/activation-targets`, `/ssot/activations` |
| Data actions | `/ssot/data-action-targets`, `.../{apiName}`, `/ssot/data-actions` (spec) |
| Search index | `/ssot/search-index`, `.../config`, `.../{nameOrId}` (spec) |
| Query | `/ssot/query-sql` (POST `{"sql": "...", "rowLimit": n}`; poll `.../{queryId}` and read `.../{queryId}/rows` when asynchronous), `/ssot/query`, `/ssot/queryv2` |
| Data kits | `/ssot/datakit/{kit}` (POST, singular), `/ssot/datakit/{kit}/manifest`, `/ssot/datakit-deployment-job/{jobId}`, `/ssot/data-kits/{kit}/components/{c}/deployment-status` and `.../dependencies`, `/ssot/data-kits/{kit}` (DELETE). The singular/plural split is in `hybrid-route-and-data-kits.md` §4 |
| Machine learning | `/ssot/machine-learning/model-setups` (POST creates the container; absent from the published spec, live on v68.0), `.../{id}/setup-versions` (POST, `status: "Training"` starts training), `.../prediction-job-definitions`, `.../configured-models`, `.../predict`, `.../alerts`. Authoring: `predictive-models.md` |

## 4. `/ssot/metadata`: the inventory call

`GET /ssot/metadata?dataspace=default` returns every DLO (`__dll`) and DMO (`__dlm`) with fields, category, primary
keys and, for DMOs, relationship edges, in one call per org.

```jsonc
{
  "metadata": [
    {
      "name": "<Object>__dll",               // __dll = DLO, __dlm = DMO, __cio = CI
      "displayName": "<Object>",
      "category": "Profile",                 // see §6
      "primaryKeys": [{ "name": "Id__c", "displayName": "Id", "indexOrder": "1" }],
      "fields": [{ "name": "Email__c", "displayName": "Email", "type": "STRING", "businessType": "TEXT" }],
      // DMOs only:
      "relationships": [{ "fromEntity": "ssot__ContactPointEmail__dlm", "toEntity": "ssot__Individual__dlm",
                          "fromEntityAttribute": "ssot__PartyId__c", "toEntityAttribute": "ssot__Id__c",
                          "cardinality": "NTOONE" }],
      "referenceModelEntityDeveloperName": "Individual",
      "indexes": [], "measures": [], "dimensions": [],   // measures/dimensions on CI objects
      "latestProcessTime": "...", "latestSuccessfulProcessTime": "..."
    }
  ]
}
```

Use it to diff two orgs quickly, to build the DMO dependency graph (§5), and to build a skip-set of names the target
already has. It is a fast first pass, not a population: `metadata-entities` and the listing endpoints have their own
omissions (`GOTCHAS.md`, "Listings and reads"), and the teardown takes populations from unions and SOQL
(`teardown.md` §7). The `type`/`businessType` vocabulary here is read-only; writes use the DLO `dataType` values in §7.

## 5. Deployment order and dependency edges

Full order, including the kinds the rest of this toolkit did not exercise:

```
 1. connections (credentialed ones by hand, hybrid-route-and-data-kits.md §1)
 2. data kit components, only where the route needs a kit (installed product kit bundles, REST-blocked streams)
 3. data streams          (create their own landing objects; skip streams a kit just provisioned)
 4. standalone DLOs       (not stream-owned, not transform outputs)
 5. transforms            (SQL before STL; after their input DLOs exist)
 6. DMOs, then DMO mappings (parents before children, in the source's creation order)
 7. relationships, key qualifiers (UI)
 8. identity resolution
 9. calculated insights
10. data graphs
11. search indexes
12. activation targets (and external activation platforms)
13. segments
14. activations
15. data action targets, then data actions
```

`pipeline-concepts.md` §1 gives the tie-break order and the rule that a topological sort over derived edges, not a
rank, decides. The general migration notes placed transforms after mappings; this toolkit's runs place them before,
because a mapping onto a transform output must wait for the transform to be ACTIVE (`GOTCHAS.md`, "Asynchronous
work"). Both are consistent once edges are derived per artifact.

Where the edges come from:

| Edge | Read it from |
|---|---|
| Stream → landing object | `stream.dataLakeObjectInfo.name`; never reconstruct it from the stream name (`pipeline-concepts.md` §8) |
| Transform → input DLOs | SQL transforms: every `\w+__dll` token in the HTML-decoded `definition.expression`. STL (batch) transforms: the source nodes in `definition.nodes` |
| Transform → output DLO | `definition.targetDlo` (SQL); output nodes / `outputDataObjects` (STL) |
| Mapping → DLO, DMO | `sourceEntityDeveloperName`, `targetEntityDeveloperName` |
| DMO → DMO | `/ssot/metadata` `relationships[]` with `cardinality` `NTOONE` or `ONETOONE`: `fromEntity` depends on `toEntity` (skip self-edges). A typical org has several hundred edges |
| Identity resolution, CI, data graph, segment | `pipeline-concepts.md` §1 |

DMO parent-first sort, as a sketch:

```python
deps = {}
for item in metadata:
    if not item["name"].endswith("__dlm"):
        continue
    for rel in item.get("relationships", []):
        if rel["cardinality"] in ("NTOONE", "ONETOONE") and rel["fromEntity"] != rel["toEntity"]:
            deps.setdefault(rel["fromEntity"], set()).add(rel["toEntity"])
# Kahn's algorithm over deps; mappings for a DMO go after mappings for every DMO it depends on.
```

## 6. Categories

Every stream and DLO has exactly one category, set at creation and **not changeable** afterwards. A DMO's category is
inherited from the **first** DLO mapped to it, which is why mappings are replayed in the source's creation order.

| Category (write value) | Use for | Constraint |
|---|---|---|
| `Profile` | People, accounts, entities to segment or unify | — |
| `Engagement` | Time series / events (transactions, clicks, claims) | `eventDateTimeFieldName` required. Pick an **immutable** date (creation date, not last-modified): a mutable event date produces duplicate rows |
| `Other` | Reference / lookup data (catalogues, locations); also time series with no immutable date | — |

**The DLO decides; the DMO follows** (corrected 2026-10-29). Choose the stream's category by what the data is, never
to save cost and never by reading the DMO. A standard DMO has no category of its own: it reads `UNASSIGNED` until a
DLO is mapped to it, and then shows the category of that first DLO. A DMO that already shows `PROFILE`, `OTHER` or
`ENGAGEMENT` is telling you something is already mapped to it; read
`GET /ssot/data-model-object-mappings?dmoDeveloperName=<dmo>` to see which DLO set it. Only then does the mapping table
below constrain you: your DLO must be compatible with the category that earlier DLO fixed. Example: in one org
`ssot__CampaignMember__dlm` read `PROFILE` only because a Marketing Cloud kit had mapped its Profile
`CampaignMember_Home` stream 25 minutes earlier.

| DLO category | Can map to DMO category |
|---|---|
| Profile | Profile, Other |
| Engagement | Engagement only |
| Other | Profile, Other |

Categories that only appear on read (platform-made objects, not posted by a migration): `Related`, `Content` and
`Vector_Embedding` (search indexes), `Directory_Table`, `Segment_Membership` (segments; see `teardown.md` §3 for the
`Segment_Membership_Category` spelling). Endpoints disagree on case (`Other`/`OTHER`); compare case-insensitively and
post the title-case form.

## 7. Types

### DLO field `dataType` (write)

`Text | Number | Date | DateTime | Boolean | Email | Phone | Url | Currency | Percent | Unsupported`. Each entry in
`dataLakeFieldInputRepresentations` needs all four of `name`, `label`, `dataType`, `isPrimaryKey`.

### `/ssot/metadata` field types (read only)

| `type` | `businessType` | Write as |
|---|---|---|
| `STRING` | `TEXT` / `EMAIL` / `PHONE` / `URL` | `Text` / `Email` / `Phone` / `Url` |
| `NUMBER` | `NUMBER` | `Number` (or `Currency`, `Percent` per the source field) |
| `DATE` | `DATE` | `Date` |
| `DATE_TIME` | `DATE_TIME` | `DateTime` |
| `BOOLEAN` | `BOOLEAN` | `Boolean` |

### CRM field type → Data 360 `dataType`

| CRM | Data 360 |
|---|---|
| Id, Reference/Lookup, String, Textarea, Picklist, Multipicklist | `Text` |
| Email / Phone / URL | `Email` / `Phone` / `Url` |
| Number, Integer, Long, Double | `Number` |
| Currency / Percent | `Currency` / `Percent` |
| Boolean / Checkbox | `Boolean` |
| Date / DateTime | `Date` / `DateTime` |
| Address, Location, Base64, Encrypted | `Unsupported` |

### CRM connector catalogue on `sourceFields`

The CRM connector validates `sourceFields[].dataType` against its own catalogue, which is not the DLO vocabulary and
not the sObject describe (`IsDeleted ... Expected TEXT, was given Boolean`). Take source fields from `POST
/ssot/connections/{id}/objects/{Object}/fields` with body `{}` (`GOTCHAS.md`, "Streams and connections"). When that
is not available, the values that satisfied it in the migration notes were: Phone → `PHONE`, Percent → `PERCENT`, URL →
`Url`, Email → `Email`, currency amounts often `Number`, and Date versus DateTime exactly as the source field. Post the
standard fields first, then add custom `__c` fields with per-field overrides.

## 8. Stream and landing object bodies

CRM stream create, Profile category. Template: `templates/crm-stream-post.json`.

```
POST /ssot/data-streams?dataspace=default
{
  "name": "<Object>_<suffix>", "label": "...",
  "datastreamType": "SFDC",
  "connectorInfo": {"connectorType": "SalesforceDotCom",
                    "connectorDetails": {"name": "<CRM_CONNECTION_NAME>", "sourceObject": "<Object>"}},
  "refreshConfig": {"refreshMode": "UPSERT", "fullRefreshIntervalDays": "NONE", "frequency": {"frequencyType": "BATCH"}},
  "sourceFields": [{"name": "...", "dataType": "...", "format": "<DateTime only>"}, ...],
  "mappings": [],
  "dataLakeObjectInfo": {
    "name": "<Object>_<suffix>__dll", "label": "...", "category": "Profile",
    "dataspaceInfo": [{"name": "default"}],
    "recordModifiedFieldName": "SystemModstamp",
    "dataLakeFieldInputRepresentations": [...]
  }
}
```

- `datastreamType` on write (read returns `dataStreamType`); `dataLakeObjectInfo` and `refreshConfig.frequency` are
  objects even though the spec says arrays (`GOTCHAS.md`, "Write shape").
- **`sourceFields` entries take only `name`, `dataType` and `format`** (DateTime:
  `yyyy-MM-dd'T'HH:mm:ss.SSS'Z'`); a `label` is refused with `JSON_PARSER_ERROR Unrecognized field "label"`.
  `fullRefreshIntervalDays: 7` was refused on a CRM stream (production, 2026-10-27); `"NONE"` worked (README,
  conflicting guidance 12).
- **`recordModifiedFieldName` is required for `UPSERT`.** Without it the create fails with the unhelpful `Index 0 out of
  bounds for length 0`.
- **Engagement** adds `eventDateTimeFieldName` (immutable date, for example `CreatedDate`) inside
  `dataLakeObjectInfo`; without it: `eventDateTimeFieldName must be supplied`.
- **Read the category from the source**; never guess it (§6: it cannot be changed).
- **Leave platform columns out** of both `sourceFields` and `dataLakeFieldInputRepresentations`: `KQ_*`, `cdp_sys_*`,
  `DataSource`, `DataSourceObject`, `InternalOrganization`, `SfdcOrganizationId`. Naming them collides with what the
  platform derives (`GOTCHAS.md`).
- **List, then filter.** `GET /ssot/data-streams/{name}` can answer 400 in some orgs for a name that exists; list with
  `GET /ssot/data-streams?dataspace=default` (paged, `GOTCHAS.md`) and match on `name` and `connectorInfo`.
- Run it afterwards: a REST-created CRM stream does not load until `POST /ssot/data-streams/{name}/actions/run`.
- Delete with its landing object: `DELETE /ssot/data-streams/{name}?shouldDeleteDataLakeObject=true` (the parameter
  is required).

Listing response shape, for reference: `{"currentPageUrl": "...", "nextPageUrl": "...", "dataStreams": [{"name",
"label", "datastreamType", "connectorInfo": {"connectorType", "connectorDetails": {"name", "sourceObject"}},
"dataLakeObjectInfo": {"name", "category", "dataLakeFieldInfoRepresentation": [...]}, "refreshConfig": {...}}]}`.
Follow `nextPageUrl` only while it advances (`GOTCHAS.md`).

Field names: only letters, digits and underscores, and landing names are cut to 40 characters (`GOTCHAS.md`, "Streams
and connections"). A field that breaks this is refused with `Field names can only contain underscores and alphanumeric
characters`; filter or rename before the POST.

Streams with a computed primary key, Ingestion API streams and adopting an existing DLO: `computed-key-streams.md`.

## 9. Transforms

Read the full definition with `GET /ssot/data-transforms/{name}?filterGroup=Big`; without `filterGroup=Big` the
response carries summary metadata only, no SQL and no node graph.

| `type` | `definition.type` | Body | Notes |
|---|---|---|---|
| `STREAMING` | `SQL` | `{"type": "SQL", "version": "<ver>", "expression": "SELECT ...", "targetDlo": "<Output>__dll"}` | Template: `templates/sql-transform-post.json` |
| `BATCH` | `STL` | `{"type": "STL", "version": "<ver>", "nodes": {...}}` | Strip read-only properties from every node, one per refusal |
| — | absent | — | Graphical (UI-built) batch transform with no node graph in the API response: **not deployable** over the API; rebuild it by hand |

- Copy only `creationType == "CUSTOM"` transforms; platform-created ones are not yours to move.
- **HTML-decode `expression`** (`&#39;`, `&quot;`, `&amp;`, `&lt;`, `&gt;`) before posting it back.
- Every DLO the SQL names must exist first, or the create fails with `Incorrect Data Transform syntax` (or
  `Some Data Lake Objects names do not exist` when it was created seconds ago; see the readiness barrier,
  `pipeline-concepts.md` §6).
- **Do not create a transform's output DLO on its own.** A standalone `POST /ssot/data-lake-objects` for it answered
  `INTERNAL_ERROR` 500 in the migration notes. This toolkit's runs do create the output DLO before the transform and
  enrol it in a data space (`pipeline-concepts.md` §12); if a standalone create of an output object is refused, let the
  transform create it.
- Changing logic later is a whole-graph `PUT /ssot/data-transforms/{name}` (`partial-deploy.md` §4).

## 10. Segments

Create body as recorded in the migration notes: `apiName`, `displayName`, `segmentType`, `segmentOnApiName` (the DMO
segmented on), data space, `includeCriteria` (HTML-decoded). Copy the field set and casing from the source segment's
read plus the spec example, and never send ids (`segmentOnId`, `marketSegmentId`; `GOTCHAS.md`). In-place edits and
publish: `partial-deploy.md` §5.

## 11. Data kit metadata types

| Type | Role |
|---|---|
| `DataPackageKitDefinition` | Top-level kit definition. `sf org list metadata` lists only org-defined (unpackaged) kits, not the managed catalogue the Data Kits setup page shows |
| `DataPackageKitObject` | Objects attached inside a kit |
| `DataKitObjectTemplate` | Object templates; segments, data graphs and identity resolution travel inside these. **`entityPayload` can embed connection details and secrets: treat retrieved XML as sensitive and keep it out of shared repos** |
| `DataKitObjectDependency` | Dependencies between kit objects |
| `DataSource` | Declared data sources (retrieved under `mktDataSources/`); also sensitive for Snowflake-style sources |
| `DataSourceBundleDefinition` | A bundle of streams in a kit (for example a CRM bundle) |
| `DataStreamDefinition`, `DataStreamTemplate`, `DataSourceObject` | Stream-side definitions; the count can be large |
| `DataObjectBuildOrgTemplate` | Build-org derived templates (often empty) |

A type that answers `INVALID_TYPE` is not available in that org or API version.

```bash
sf org list metadata -m DataPackageKitDefinition -o <ALIAS> --json
sf org list metadata -m DataSourceBundleDefinition -o <ALIAS> --json
```

Read and retrieve only; the teardown never sends destructive deploys of these (`teardown.md` §1). Managed catalogue
kits are replicated by product install or the Data Kit setup page, not by retrieving their IP.

## 12. Installed Salesforce-managed product kits

This is the one case where the migration notes' "deploy the kit when the target has it" applies (README, conflict 1):
a Salesforce-managed product kit already installed in the target that provisions standard CRM streams. It saves
hand-mapping the CRM connector catalogue. It does not apply to org-built DevOps kits.

1. **Find it.** `sf org list metadata` will not show a managed kit. The migration notes read `GET /ssot/data-kits`,
   whose `dataKitDetails[]` carries `developerName`, `label`, `dataKitType` (`FILEBASED`, `NONE`), `components`
   (stream bundles, connections) and `publishingSequence`; in this toolkit's orgs that call answered 500 (README,
   conflict 8). If it fails, read the bundle names from the Data Kits setup page.
2. **Connection first.** The CRM connection must exist and be connected in the target.
3. **CRM org id.** The 15-character id of the CRM org behind the connection (`sf org display -o <ALIAS> --json`,
   `result.id`, first 15 characters).
4. **Deploy, one of two mechanisms** (the bodies differ). Template: `templates/datakit-crm-bundle-deploy.json`.
   - Connect REST: `POST /ssot/datakit/{kit}?asyncMode=true` (singular here; README, conflict 8) with
     `{"components": [{"type": "DataStreamBundle", "config": {"connectorType": "CRM", "bundleName": "<bundle>",
     "forceNoRefresh": false, "bundleConfig": {"orgId": "<15-char org id>"}}}]}`. Answers 201 with a `jobId`; the work
     is asynchronous.
   - Invocable flow: `POST /services/data/v{ver}/actions/custom/flow/sfdatakit__DeployDataKitComponents` with
     `{"inputs": [{"dataKitNameInput": "<kit>", "dataKitComponentsInput": "<components JSON>",
     "dataKitDataSpaceInput": "default"}]}`. Here a CRM bundle nests the org id as `bundleCRMConfig.OrgId`, not
     `bundleConfig.orgId`. It answers `isSuccess: true` with a `Flow__InterviewGuid` and status `Waiting`; that is
     normal, the flow continues asynchronously.
5. **Verify.** Poll the job (`hybrid-route-and-data-kits.md` §4) or SOQL `SELECT DataKitName, DeploymentStatus,
   DeploymentError FROM DataKitDeploymentLog WHERE DataKitName = '<kit>'`, then read every expected stream back by
   name. A 201, a `jobId` or a flow `isSuccess` is not the verdict; `componentIds` can be empty until processing
   advances.
6. **Gap-fill** with `POST /ssot/data-streams` only for objects and fields the kit did not cover.

Do not rely on a product kit alone when names are custom, objects are in no kit, fields diverge heavily between orgs,
or the kit is not installed in the target.

`JSON_PARSER_ERROR` on the deploy means a `config` does not match the polymorphic schema for its `type`, typically
the flow's `bundleCRMConfig` nesting sent to the REST endpoint or the reverse.

## 13. What the API cannot move

- Graphical STL transforms with no node graph in the read: rebuild by hand.
- Connection credentials: the connection record can sometimes be created, but credentials read back masked and must be
  entered in the target (`hybrid-route-and-data-kits.md` §1 lists which connections are recreatable at all).
- Key qualifier designations: UI only (`field-fidelity-and-key-qualifiers.md`).
- Machine learning models: no artifact kind.

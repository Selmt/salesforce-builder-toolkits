# The hybrid route, and when to use a data kit

Established August–October 2026 across a development sandbox, preprod, QA and production. The route that worked:
**data kits for the streams the Connect API cannot create, Connect REST for everything else, kits first.** Updated
with a check of field reports on 2026-10-17: uploaded-file streams moved from the kit side to the Connect REST side.

## 1. Which surface owns what

| Artifact | Create/update | Read/inventory | Delete (teardown) |
|---|---|---|---|
| Ingestion API and `StreamingApp` connections | Connect REST | Connect REST (per `connectorType`) | Connect REST, by `id` |
| Credentialed connections (Snowflake, Databricks, CRM, file, commerce) | Setup UI per org | Connect REST | Connect REST, by `id` |
| Zero-copy Snowflake/Databricks streams | Connect REST (`dataAccessMode: Direct_Access`) | Connect REST | Connect REST |
| Ingest-mode Databricks / `DataConnector` streams | **Data kit** (REST refuses: `DATABRICKS is not supported`). A check of field reports found nothing on an API route since the Databricks ingestion connector went GA around July 2026, so this stays unverified rather than confirmed (2026-10-17: search with no result, so no permalink) | Connect REST | Connect REST |
| Uploaded-file streams | **Connect REST** `POST /ssot/data-streams` with the `UploadedFiles` connector and `datastreamType: CONNECTORSFRAMEWORK`; a data kit also works. The CSV upload is manual | Connect REST | Connect REST |
| Ingestion API streams with a plain key | Connect REST | Connect REST | Connect REST |
| Ingestion API streams with a formula key | Connect REST via pre-create + adopt (`computed-key-streams.md`), or a kit | `DataSourceObject` metadata for the formula text | Connect REST |
| CRM streams | Connect REST, or an installed product kit's bundle | Connect REST | Connect REST |
| DLOs, DMOs, mappings, relationships, transforms, identity resolution | Connect REST | Connect REST | Connect REST |
| Calculated insights, data graphs, segments, activations | **Connect REST only** | Connect REST | Connect REST |
| Key qualifier designations and named assignments | **Data Cloud Setup UI only** (no Connect API; file-based data kits gained key qualifier definition syntax in Sep 2026, see `field-fidelity-and-key-qualifiers.md` §3) | UI only (screenshot and diff) | UI only |
| Journey and Data-Cloud-triggered Flows | Metadata API (`sf project deploy -m Flow:...`) | Metadata/Tooling API | Tooling API (flow versions), human-run |
| CMS email content that binds a data graph | Connect CMS REST | Connect CMS REST | Unpublish only; never delete a variant |
| Kit definitions, templates, manifests | Metadata API deploy; UI for authoring | `sf org list metadata -m DataPackageKitDefinition`, `GET /ssot/datakit/{kit}/manifest` | `DELETE /ssot/data-kits/{kit}` |

## 2. Why not one full DevOps kit

A DevOps data kit that packaged a whole setup was examined in August 2026 (1515 members across 15 metadata types).
Findings that decide the question:

- **Coverage.** It carried 2 of 2 identity resolution rulesets, 9 of 9 transforms and 23 of 24 CIs, but only **15 of
  64 segments**. Segments, data graphs and identity resolution travel inside `DataKitObjectTemplate`, so the manifest's
  type breakdown says nothing about coverage; classify members against the org.
- **Publish sequence.** The stored sequence violated **115** real dependency edges; 30 of 86 entries needed moving.
  Identity resolution sat dead last although 41 entries selected `Unified*` DMOs; seven of nine transforms preceded
  their own output objects; all segments sat above what they filter on. A rehearsal org that already has the
  rulesets can appear to succeed with the order still wrong; a fresh org will not.
- **Missing members.** One `FieldSrcTrgtRelationship` of 22 was absent, and one consent DMO was packaged with field
  maps for one of its two sources only. A DMO mapped from half its sources looks healthy and is quietly wrong.
- **Opaque failures.** Phase 2 failures arrive as `DataKit Job Failed due to Internal Error` with no object named.

Use a full kit only as a trial, against a fully torn-down target, recording per component what landed and the
platform's error text. The likely outcome is a split: kit for ingestion, Connect REST for the model and everything
downstream.

## 3. When a kit is the right tool

- The stream cannot be created over REST: ingest-mode Databricks (and other ingest-mode `DataConnector` streams).
  Uploaded-file streams no longer belong on this list: they can be created with `POST /ssot/data-streams` (see the
  table in §1).
  The earlier advice to kit-deploy them is kept in the README under "Conflicting guidance", conflict 5.
- A **Salesforce-managed product kit** is already installed in the target (for example a CRM sales kit that
  provisions standard `*_Home` CRM streams). Deploying its bundles avoids hand-mapping connector catalogue types.

When **not** to use a kit:

- For data graphs, CIs or segments. Use direct POSTs; they name what is wrong. Data kit graph deploys were still
  unreliable in October 2026 with no fix shipped: data graph kit deploys were reported failing in large numbers, with open bugs (component left in an error state) (dependency
  on `DeploymentLog`) and an open issue (`name is already taken`).
- When the target is not clean (a partial earlier attempt): `Unable to update the DLO: <fields>`.
- For anything you cannot verify by reading back by name afterwards.

## 4. Kit deploy procedure (org-built DevOps kit)

Prerequisites: Data Cloud Architect permission set; both orgs authorised in the `sf` CLI with explicit aliases; a data
space with the **same name** in both orgs; credentialed connections already created and authorised in the target.

```bash
# 1. Manifest. Note the SINGULAR "datakit".
sf api request rest "/services/data/v66.0/ssot/datakit/<KIT_NAME>/manifest" -o <SOURCE_ALIAS>
#   -> {"dataKitMembers": [{"entityName": "<MetadataType>", "developerName": [...]}]}  convert to package.xml

# 2. Retrieve from the source.
sf project retrieve start --manifest manifest/<KIT_NAME>-package.xml -o <SOURCE_ALIAS>

# 3. Strip key qualifier files. Not optional, and after EVERY retrieve(). File-based kits gained key
#    qualifier definition syntax in Sep 2026 (core PR 139928); re-test before relying on kits to carry designations.
cd force-app/main/default/objects && find . -name 'KQ_*' -exec rm {} \; && cd -

# 4. Deploy to the target. Always name it.
sf project deploy start --manifest manifest/<KIT_NAME>-package.xml -o <TARGET_ALIAS>

# 5. Re-authorise any connector that reads inactive in the target, then redeploy.
```

Phase 1 above moves templates only. Phase 2 instantiates components (no CLI equivalent):

```
POST /services/data/v66.0/ssot/datakit/<KIT_NAME>?asyncMode=true     # singular; asyncMode is mandatory
{"components": [{"type": "DataStreamBundle", "config": {
   "connectorType": "MORECONNECTORS", "bundleName": "<BUNDLE_NAME>",
   "bundleConfig": {"connectionName": "<CONNECTION_NAME>"}}}]}

GET  /services/data/v66.0/ssot/datakit-deployment-job/<jobId>          # poll until terminal; >200 s is normal
GET  /services/data/v66.0/ssot/data-kits/<KIT_NAME>/components/<c>/deployment-status   # plural; informational only
```

Template: `templates/datakit-bundle-deploy.json`.

### Bundle `connectorType` is a shape discriminator

It has no relation to the connection's own `connectorType`. Values: `COMMERCE, EXTERNAL, MORECONNECTORS, CRM,
INGESTAPI, STREAMINGAPP`. Proven August 2026:

| Platform connector | Stream `dataAccessMode` | Bundle `connectorType` | `bundleConfig` key |
|---|---|---|---|
| Databricks (ingest) | `INGEST` | `MORECONNECTORS` | `connectionName` |
| UploadedFiles | `INGEST` | `MORECONNECTORS` | `connectionName` |
| Ingestion API | `INGEST` | `INGESTAPI` | `connectorName` |
| Zero-copy external | `DIRECT_ACCESS` | `EXTERNAL` | `connectionName` (inferred from the refusals, not deployed) |
| CRM | — | `CRM` | `orgId` (15-character CRM org id; from the published examples) |

The published payload guide calls `EXTERNAL` "the BYOL bundle, which is what Databricks uses". For ingest Databricks
that is wrong and fails slowly: three ~90 s attempts with `Unable to create a Datastream using external dlo names... Please try again`, while none of the named objects existed. `MORECONNECTORS` with everything else identical
completed clean.

Cheap discovery: the POST validates shape synchronously. A `connectorType` outside the enum answers
`POST_BODY_PARSE_ERROR: Invalid value for Cdp DataKit Bundle Connector type`; a wrong `bundleConfig` key answers
`JSON_PARSER_ERROR: Unrecognized field "<key>"` (`connectionName` is accepted only by `EXTERNAL` and
`MORECONNECTORS`). It does **not** validate the bundle name: a wrong one still returns a `jobId` and the job then says
`Provided bundle does not exist in the data kit`.

Phase 2 component types for non-stream artifacts (if a kit instantiate is unavoidable): segment `MarketSegment` with
config key `name`; CI `CalculatedInsight` with `apiName`; data graph `DataGraph` with `name`. The name is the
**template** name, which can differ from the resulting component (template `..._X2` produced segment `..._X`).

### Verify

- `componentIds: []` is normal even on success.
- `deployment-status` is sticky across attempts and reports errors for artifacts that are fine after a redeploy.
- The only verdict: `GET /ssot/data-streams/<expected-name>` for each stream the kit should create, by name, never
  from a listing. Expected names are the manifest's `DataStreamTemplate` members minus a trailing `_<13 digits>`.
- Existence is not readiness: Databricks streams arrive ACTIVE; uploaded-file streams arrive INACTIVE,
  `isEnabled: false`, until a CSV is uploaded. That is their correct resting state and also not a working stream.
  An engineer stated that only the data kit path creates an uploaded-file stream as INACTIVE; the Connect API should never do so.
- A kit job can report success while its component sits in an error state: `DataKitDeployPolling job executed
  successfully, but component is in error state`. This is one
  more reason to read every artifact back by name.
- A kit job can show all components present within about 90 s and report its failure more than five minutes later.

### Kit traps

- **Endpoint spelling is split.** `POST ssot/datakit/{kit}` works; `POST ssot/data-kits/{kit}` answers `Data Kit
  <kit> is a local data kit and cannot be deployed in this org` (reads as ownership, is only the URL).
  `deployment-status` works only on the plural path. `datakit-deployment-job/{jobId}` works; other spellings 404.
- **`GET /ssot/data-kits` returns 500** (`DataSourceBundleDefinition ... bundle is null`) on every org tried. There is
  no REST enumeration of org-built kits. Managed-package kit manifests answer `DataKitSpidering is not allowed`.
- **The kit's connection is not in its `DataSource` member** reliably (`{type}_{name}` in one kit, `{name}` in
  another). Read it from the kit's streams in the source org.
- **Numbered duplicates** (`Object3`, `Object4`) come from repeated kit authoring in the **source**; the manifest names
  them. Clean the source or edit the manifest. Number suffixes have also been reported on data streams deployed
  through data kits; the reported workaround is to edit the package by hand.
- **Data graphs deployed by a kit are renamed.** Since August 2026 a graph deployed by a data kit gets its data space
  as a prefix on its API name, according to a data graph product team. Anything
  that binds a graph by API name (CMS content, flows) must use the prefixed name.
- **Undeploy leaves stale graph pieces.** Undeploying a kit that carried data graphs can leave graph fragments behind
  that block later undeploys. The fix in October 2026 was a manual backend cleanup job run by Salesforce, so this
  needs a support case.
- **Connectors land inactive** after a kit deploy according to Salesforce documentation. In August 2026 Databricks
  and UploadedFiles connections stayed active; check rather than assume.

### CLI and packaging options for phase 2

- There is still no official `sf` command for phase 2. A community plugin (`sf plugins install
  plugin-datakit-devops`) adds `sf datakit devops deploy start -n <kit>`, which presses Deploy Data Kit through the
  Connect API. The `sf datacloud` commands are not GA.
  Treat the plugin as unsupported and verify by reading back, exactly as for the REST call.
- Support guidance: standard data kits can be added to managed or unmanaged packages; other kits use the one-click
  deploy on the data kit setup page.

## 5. Running order of the hybrid route

1. Credentialed connections created and authorised by hand in the target.
2. Data kits for the REST-blocked streams (ingest-mode `DataConnector` streams), deployed and instantiated, each
   stream read back by name.
3. Connect REST engine: connections it can create → streams (including uploaded-file streams; upload their CSVs by
   hand) → DLOs → transforms → DMOs, then **stop before the
   mapping tier** and print the key qualifier designations a person must make in Setup.
4. Key qualifier designations in Data Cloud Setup.
5. Connect REST engine again (it re-reads the target and skips what landed): mappings → relationships → identity
   resolution → CIs → data graphs → segments.
6. Run what exists but has never run (transforms, CIs): check `lastRunStatus=SUCCESS`, not existence.
7. Flows and CMS content by their own APIs (see `partial-deploy.md`).
8. Verify by diffing source and target artifact by artifact.

Running kits last turns every dependent into a wall of BLOCKED that describes the order rather than a fault. A
failed kit holds back only what stands on its streams: walk the plan's dependency edges in reverse from the missing
landing object to name what cannot be attempted, and continue with `--partial`.

## 6. Removing a kit

| Step | Call | Notes |
|---|---|---|
| Enumerate | `sf org list metadata -m DataPackageKitDefinition -o <alias>` | The only way |
| Back up | `GET /ssot/datakit/{kit}/manifest` | After the delete it answers 500 `DataKit not found or inaccessible` |
| Undeploy | not needed | `POST .../undeploy` answers 400 when no components are deployed |
| Delete | `DELETE /ssot/data-kits/{kit}` | 204 in about a second; removes the kit and its own metadata members |

- Deleting a kit definition leaves everything it instantiated running; streams, DLOs and mappings are removed by
  the normal teardown tiers. Kit presence and artifact presence are independent; never infer one from the other.
- Metadata listings lag a kit delete by up to about five minutes for some types (`DataCalcInsightTemplate`);
  `DataSourceObject` rows drop within seconds. Re-check before calling anything a leftover.
- Kept on purpose: custom fields on standard DMOs, the connection's `DataSource` row and its key qualifier entities.
- Two kits deployed from the same source can veto each other's delete. See conflict 3 in the README for the
  human-run exception.

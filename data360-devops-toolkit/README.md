# Data 360 DevOps toolkit

Moving a working Data 360 (Data Cloud) configuration from one org to another, keeping two orgs in step after the
first move, and tearing a rehearsal org back down to a clean state. Everything here was learned by doing it on
several enterprise orgs (development sandbox to preprod to QA to production) between July and October 2026, against
Connect REST API v66.0–67.0. It covers the deployment pipeline ideas that make org-to-org moves safe (selection
files, presets, dry run then apply, drift, target confirmation, protected orgs), the hybrid route (data kits only for
the streams the API cannot create, Connect REST for everything else), data graphs, computed-key streams, partial
deploys, teardown, field fidelity and key qualifiers, Calculated Insight SQL, REST
auth, Einstein Studio no-code models (clustering and the same create/train flow for other predictive capabilities), and how long things take.

Every behaviour claim was observed against a live org unless it says otherwise. Each finding carries the month it
was established. Treat anything older than two releases as worth re-checking. Facts marked "(<date>)" were added from a review of field reports on 2026-10-17; they are reports from Salesforce teams, not yet reproduced with this toolkit.

The tooling these learnings came from (a Python deploy engine with `select`, `sync`, `gate`, `rerun`, a teardown
tool and REST helpers) lives in a separate project, **D360 DevOps**. This toolkit does not depend on it: the runbooks give the endpoints, bodies, error strings and order of
operations so you can reproduce each step with `curl`, the `sf` CLI, or your own client.

## Reference implementation: D360 DevOps

The D360 DevOps project (not part of this repository) has working code rather than a recipe: `d360deploy/deploy.py` (`select`, `sync`, `gate`,
`rerun`, dry run by default, `--apply --confirm-target-url`), the `d360-rest/` helpers and teardown, and the
`.d360-migration/` runbooks. Start from its `README.md` and `docs/DATA360-DEPLOY-QUICKSTART.md`.

- It was built on one customer project, so its presets, org tags, protected-org list and examples are that
  project's. Replace them with the current project's before running anything; credentials go in a local `.env`
  (copy `.env.example`), never in the repo.
- When a lesson here came from running that code, the runbook says what happened; the code shows how it was done.

## Contents

| File | What it is |
|---|---|
| `AGENT_INSTRUCTIONS.md` | Pasteable instruction block for an AI agent doing a Data 360 org-to-org move or teardown |
| `GOTCHAS.md` | Symptom → cause → fix for every failure met so far, grouped by area |
| `runbook/pipeline-concepts.md` | How a safe deploy pipeline is shaped: roots vs dependencies, selection files, presets, dry run/apply, drift vs unhealthy, readiness, minted names, confirm-target, journals |
| `runbook/hybrid-route-and-data-kits.md` | Which surface owns what (Connect REST, data kits, Metadata API, `sf` CLI), when to use a kit and when not, the kit deploy procedure and its traps, removing kits |
| `runbook/connect-api-catalog.md` | Generic migration catalog: which API, spec/docs/Postman, endpoint groups, `/ssot/metadata` inventory, full deployment order and edge derivation, categories, type vocabularies, CRM stream and transform bodies, data kit metadata types, installed product kits |
| `runbook/dmo-mapping.md` | Custom DMO create/PATCH, DLO→DMO mapping create, reading maps, adding/deleting/re-pointing field pairs, category and type compatibility |
| [Azure Blob CSV field checks](runbook/azure-file-schema.md) | Read-only file discovery, stream selection and lake-field comparison before changing a mapping |
| `runbook/data-graphs.md` | Creating, copying and recreating a data graph with `POST /ssot/data-graphs`; consumers that block a delete |
| `runbook/computed-key-streams.md` | Streams whose primary key is a formula: pre-create the landing object, then adopt it; changing a formula; kit-managed streams |
| `runbook/partial-deploy.md` | Deploying a named handful of artifacts and nothing else; segment PATCH vs recreate; re-pointing a mapped field; journey flows |
| `runbook/teardown.md` | Connect-only teardown policy, tier order, DMO-first rule, async settle, protected orgs, order file |
| `runbook/field-fidelity-and-key-qualifiers.md` | Columns and mapping pairs that go missing between orgs, how to add a pair in place, key qualifier designation (UI-only) and the `KQ_` column rules |
| `runbook/identity-resolution.md` | Identity resolution rulesets: match rules the platform accepts, filters (allowlist, unquoted values, API v67 reads), full-body updates, run and verify, Apex duplicate lookup through the link DMO, delete blockers (CRM enrichments), data space filter removal and primary-key re-keying |
| `runbook/calculated-insights-sql.md` | CI create body, SQL constraints, edit limits, delete order, read/write quirks |
| `runbook/predictive-models.md` | Einstein Studio no-code models: container, field profile, clustering setup version, training. The spec omits the container POST |
| `runbook/rest-auth.md` | Client-credentials External Client App for Connect REST, scopes, JWT bearer alternative and CI/CD secrets, the `sf` CLI token trap |
| `runbook/timings.md` | Measured durations for creates, kit phases, settles, teardown passes and full runs |
| `templates/` | Placeholder payloads: data graph POST, CI POST, segment PATCH, CRM stream POST, SQL transform POST, DMO mapping POST, DMO field-mapping PATCH, DLO seed + stream adopt, data kit bundle deploy (DevOps kit and installed product kit CRM bundle), preset, selection file, teardown order file, key qualifier worklist, `.env` example |
| `scripts/d360_rest.py` | Minimal standard-library Connect REST client: client-credentials token (or a supplied access token), paging that refuses short reads, response unwrap, `already_exists()`/`create_or_skip()`, `run_action()`, `query_sql()` and a `SQL` command |
| `scripts/ir_tool.py` | Identity resolution helper on the `sf` CLI session: one-line ruleset status, wait for a run, link counts per source (cache-busted SQL), full update body with only the filter changed |
| `scripts/data_graph_to_input.py` | Turns a `GET /ssot/data-graphs/{name}` response into a POST body (strip read-only fields, restore enum casing) |

## Quick start

```bash
# 0. One External Client App per org (client credentials, run-as user with Data Cloud Admin). See runbook/rest-auth.md.
cp templates/env.example .env    # fill in D360_<TAG>_INSTANCE_URL / _CLIENT_ID / _CLIENT_SECRET per org

# 1. Smoke test each org and read the resolved host aloud
python3 scripts/d360_rest.py <SOURCE> GET data-model-objects --limit 1
python3 scripts/d360_rest.py <TARGET> GET data-model-objects --limit 1

# 2. Copy one data graph (dependencies must already exist in the target)
python3 scripts/d360_rest.py <SOURCE> GET data-graphs/Account_Contact_Graph > /tmp/graph.json
python3 scripts/data_graph_to_input.py /tmp/graph.json > /tmp/graph-post.json
python3 scripts/d360_rest.py <TARGET> POST data-graphs @/tmp/graph-post.json
python3 scripts/d360_rest.py <TARGET> GET data-graphs/metadata      # poll until Ready
```

For a whole environment, read `runbook/pipeline-concepts.md` and `runbook/hybrid-route-and-data-kits.md` first; the
order of operations is in both.

## Conflicting guidance

Earlier notes, skills and project runbooks disagree on eleven points. The recommendation is the newer, live-tested
side; the other side is recorded with the situation in which it still applies. Points 5 to 7 come from a check of field reports
on 2026-10-17 and correct statements this toolkit made itself; the superseded text is quoted so older copies can be
recognised. Points 8 to 10 come from folding a general migration skill and MCP-session authoring notes into this
toolkit on 2026-10-17.

### 1. Data kits versus Connect REST

- **Recommended (Aug–Oct 2026, tested on four orgs): the hybrid route.** Deploy data kits only for the streams the
  Connect API refuses to create (ingested Databricks and other ingest-mode `DataConnector` streams, and optionally
  formula-key streams). Uploaded-file streams were removed from this list on 2026-10-17 (see point 5). Create everything else (connections that can be created, streams,
  landing objects, transforms, DMOs, mappings, relationships, identity resolution, calculated insights, data graphs,
  segments) through Connect REST. Kits run **first**, because their streams build landing objects that later
  artifacts stand on. Create data graphs, calculated insights and segments through Connect REST, never through a
  kit. Never accept a kit's success without reading every expected artifact back by name.
- **The other view:** an earlier general migration note prefers deploying an installed data kit whenever the target
  already has one that bundles the streams, to avoid hand-building stream payloads. That still applies to
  **Salesforce-managed product kits** that are installed in the target (for example a CRM Sales kit that provisions
  standard `*_Home` CRM streams): deploying their bundles is reasonable and saves catalogue mapping work. It does
  not apply to org-built DevOps kits used to carry custom configuration, where the evidence is that phase 1 of a
  data graph kit reported `9/9 components, 0 errors` while zero graphs existed in the target, phase 2 refused all
  four with `DataKit Job Failed due to Internal Error`, and the same graphs then went in by direct POST in minutes.
- **Why:** the direct API names the missing object in its error; the kit names nothing. A full-environment DevOps
  kit measured in August 2026 also carried only 15 of 64 segments and a publish sequence that violated 115
  dependency edges, so it could not have been the whole route anyway. In October 2026 a Data Kit Reliability war
  room reported more than 5,000 data graph errors in three days with no fix shipped.

### 2. Deleting standard `ssot__` DMOs

- **Capability (measured Aug 2026): standard DMOs accept DELETE.** When a landing object is the last thing mapped
  into a DMO, delete the DMO first, then the landing object, then the stream. `ssot__Account__dlm` refused three
  times with `MATCH_PRECONDITION_FAILED` and then answered 204 once its consumers had settled; deleting
  `ssot__Product__dlm` released a landing object previously written off as stranded. For a standard DMO the DELETE
  releases the association; the standard object itself remains available.
- **Policy (Oct 2026 runbook on a shared org): do not delete standard DMOs that other consumers still use.** That
  runbook's rule "standard DMOs are never deleted" is the correct choice there, because the standard DMOs carried
  mappings from unrelated sources, platform-standard inbound relationships, and a Salesforce-shipped semantic model
  that read their fields.
- **Resolution:** it is a capability-versus-policy question. Delete a standard DMO only when your teardown owns the
  last mapping into it **and** no other consumer remains: no other source's mappings (including CRM connector
  mappings), no semantic model or data object reading its fields, no other streams, segments, graphs, CIs or flows.
  If something else still uses it, keep the DMO and free your landing object by giving the DMO a second source or
  re-keying (see `runbook/teardown.md`). Never enumerate the standard model and ask for all of it.

### 3. Teardown method: Connect API only, or Metadata API too

- **Recommended (policy since Aug 2026): teardown deletes through the Connect API (`/ssot/*`) only.** Do not send
  destructive Metadata API deploys and do not delete `DataStream` sObject rows with `sf data delete record` as part
  of a teardown. Deleting a stream's metadata chain or runtime row leaves its landing object as an INACTIVE row that
  no listing serves, that will not delete, and whose developer name stays reserved; one such row blocked a
  Databricks kit for days.
- **The other view:** a general migration note lists Metadata API kit types (`DataPackageKitDefinition`,
  `DataKitObjectTemplate`, `DataStreamTemplate`, `DataSourceObject`, and so on) as normal working types. That is
  right for **retrieve, inventory and packaging** (kit manifests, `sf org list metadata`, retrieving flows), which
  remain fully supported.
- **Narrow exception, human-run only:** two situations needed a destructive Metadata deploy and nothing in `/ssot/`
  reached them: two org-built kits deployed from the same source that veto each other's delete (`referenced
  elsewhere in Salesforce ... : Data Stream Template`), and orphan kit metadata (`DataKitObjectTemplate`,
  `DataKitObjectDependency`, `DataStreamTemplate`) left behind after removing a stream from a kit in the UI, which
  blocks the stream delete with `412 CANNOT_DELETE_ENTITY`. In both cases a person reviewed the exact members, never
  included `DataSourceObject` rows of a live stream, and sent one metadata type per deploy (a mixed deploy is
  all-or-nothing). Automation must not do this.

### 4. Which API owns what

Runtime Data 360 objects go through Connect REST; several things a migration depends on are not Data 360 objects
and live only in the Metadata API. Document the split in every plan:

| Thing | Surface |
|---|---|
| Streams, landing objects, DMOs, mappings, relationships, transforms, identity resolution, CIs, data graphs, segments, activations, data spaces | Connect REST `/ssot/*` |
| Semantic data models | Connect REST `/ssot/semantic/models`, rebuilt member by member (no Metadata API type; data kits drop model filters). See `../data360-semantic-layer-toolkit/runbook/moving-models.md` (2026-10-24) |
| Data kit definitions and manifests, kit templates | Metadata API retrieve/deploy plus `GET /ssot/datakit/{kit}/manifest` |
| Segment- and Data-Cloud-triggered Flows, journey flows | Metadata API (`sf project retrieve/deploy -m Flow:...`); flow versions via Tooling API |
| CMS managed content (email bodies that bind a data graph) | Connect CMS REST, not `/ssot/` |
| Stream formula text (computed columns) | Visible only in `DataSourceObject` metadata; a plain stream GET shows `mappings: []`. The runtime binding is written by the Connect API stream create and by an additive `PATCH /ssot/data-streams/{name}` that adds a new formula (CRM streams, 2026-10-30); a `DataSourceObject` deploy that edits a formula is a no-op (proven Sep 2026) |
| Key qualifier designations and named assignments | Data Cloud Setup UI only (file-based data kits gained key qualifier syntax in Sep 2026, untested here) |
| Credentialed connections | Setup UI in each org |

### 5. Uploaded-file streams: data kit or Connect REST

- **Current (2026-10-13/14):** uploaded-file streams can be created through the Connect API with `POST
  /ssot/data-streams`, the `UploadedFiles` connector and `datastreamType: CONNECTORSFRAMEWORK`. An engineer added that
  the Connect API should never create such a stream as INACTIVE (only the data kit path does) . They belong on the Connect REST side of the hybrid route.
  Proven 2026-11-08 on a production org: a stream recreated over an already-uploaded file with category Other
  loaded all rows; the UI had created both uploads as Profile (`runbook/uploaded-file-streams.md`).
- **Superseded:** "Deploy data kits only for the streams the Connect API refuses to create (ingested Databricks and
  other ingest-mode `DataConnector` streams, uploaded-file streams, ...)" and, in the agent instructions, "Data kits
  only for streams the Connect API refuses (... uploaded-file streams)". A kit still works for them; it is no longer
  required.
- **Unchanged:** ingest-mode Databricks streams stay on the kit side. A check of field reports found nothing on creating them
  over the API since the Databricks ingestion connector went GA around July 2026, so treat that as unverified, not
  as confirmed impossible.

### 6. Changing a data graph in place

- **Current (2026-10-09/13):** No documented edit endpoint existed for an existing graph in Oct 2026. Until one is documented and answers in your org, keep using delete and recreate (`runbook/data-graphs.md` §6).
- **Superseded:** "There is no PATCH or PUT for a graph." That was true when written (Aug 2026) and remains the
  practical position until the endpoint is public, but it is no longer a permanent property of the platform.

### 7. Subqueries and `COUNT(DISTINCT)` in calculated insights

- **Current (Aug 2026):** calculated insights have a DCSQL dialect, selected with
  `"queryDialect": "DCSQL"`, that accepts CTEs and `FROM (subquery)` over the Connect API. A query with
  `COUNT(DISTINCT CASE...)` inside a `FROM` subquery failed only on an unrelated bug. Known issues: relationship generation, and an unscheduled DCSQL CI fails to save (add a schedule).
- **Superseded:** "Subqueries: not supported; chain CIs" and "`COUNT(DISTINCT x)`: not supported; use
  `APPROX_COUNT_DISTINCT(x)`", stated without a dialect. Both still hold for the default dialect.
- **Unchanged:** neither dialect produces rows for keys with no source rows, so the missing-zero problem still needs
  the decision-facts pattern in `../data360-byoc-toolkit/`.

### 8. Data kit deploy path and kit inventory

- **Recommended (measured Aug 2026, four orgs):** instantiate with `POST /ssot/datakit/{kit}?asyncMode=true`
  (singular). The plural `POST /ssot/data-kits/{kit}` answered `Data Kit <kit> is a local data kit and cannot be
  deployed in this org` for org-built kits. `GET /ssot/data-kits` answered 500 (`DataSourceBundleDefinition ... bundle
  is null`) on every org tried; enumerate org-built kits with `sf org list metadata -m DataPackageKitDefinition`.
- **The other view:** a general migration note follows the spec: plural `POST /ssot/data-kits/{kit}?asyncMode=true`
  with `CdpDataKitDeployInputRepresentation`, the singular path as a "legacy" spelling, and `GET /ssot/data-kits` as
  the authoritative list including managed catalogue kits (`dataKitDetails[]`). It also documents the invocable flow
  `sfdatakit__DeployDataKitComponents`. That was written about **installed Salesforce-managed product kits**, which
  this toolkit did not deploy over REST; it may hold there.
- **Resolution:** for an org-built kit use the singular path. For an installed product kit try the singular path,
  then the plural, then the flow (`runbook/connect-api-catalog.md` §12), and record which one answered. Treat
  `GET /ssot/data-kits` as "works in some orgs"; never conclude a kit is absent because it failed.

### 9. Auth grant for scripts: client credentials or JWT bearer

- **Recommended (this toolkit, Jul–Oct 2026):** a client-credentials External Client App per org with a run-as user
  holding Data Cloud Admin (`runbook/rest-auth.md` §1). One secret per org, no certificate handling.
- **The other view:** a general migration note prefers env-based JWT bearer for automation. That is equally valid,
  and is the better fit when a CI system already manages private keys or when a client secret may not leave a vault.
  `runbook/rest-auth.md` §5 has the setup; `scripts/d360_rest.py` takes the resulting token through
  `D360_<TAG>_ACCESS_TOKEN`.
- **Not either:** the token printed by `sf org display` for anything longer than a few minutes (`runbook/rest-auth.md`
  §4).

### 10. Write shapes and verbs recorded in older notes

Each line: the older statement, then what this toolkit uses and why. The older statements came from MCP-session
authoring notes (Jul 2026) unless marked "migration note".

| Older statement | Use instead | Evidence |
|---|---|---|
| Add a field pair with `POST .../{map}/field-mappings` and a single-object `fieldMapping` (`fieldName`, `targetFieldName`) | `PATCH .../{map}/field-mappings/{fieldMap}` with `fieldMapping: [{sourceFieldDeveloperName, targetFieldDeveloperName}]` | POST answered `405 "Allowed are DELETE,PATCH"` (Aug 2026); PATCH proven to add and merge (`runbook/field-fidelity-and-key-qualifiers.md` §2) |
| CI body `sqlQuery`, `publishScheduleType` (`Manual`/`Hourly`/`TwentyFour`), `targetDataModelObjectName` | `expression`, `publishScheduleInterval` (`NotScheduled`/`One`/…/`TwentyFour`), `definitionType`, `dataSpaceName` | Spec `CdpCalculatedInsightInputRepresentation`; many CIs created and copied this way (`runbook/calculated-insights-sql.md`). The older names look like an MCP tool's parameters |
| Custom DMO body `developerName`, `label`, `sourceObject` | `name`, `label`, `dataSpaceName`, `category`, `fields[]` | Spec `post-DMO-input-example` (`runbook/dmo-mapping.md` §1) |
| Change CI SQL by `PATCH` | Delete and recreate; a PATCH that adds a dimension is refused | `runbook/calculated-insights-sql.md` §4. An SQL-only PATCH with unchanged aliases may work; test on a rehearsal org first |
| Read a DLO's mappings with `?sourceEntityDeveloperName=` (migration note) | `?dmoDeveloperName=` (proven) or `?dloDeveloperName=` (spec) | Other spellings answered 400 here |
| Never create a transform's output DLO standalone; it answers 500 (migration note) | Create the output DLO first, in a data space, then the transform (AGENT_INSTRUCTIONS rule 9) | Worked on every transform in this toolkit's runs. If a standalone create of an output object is refused, fall back to letting the transform create it |
| Deploy order with transforms after mappings (migration note) | Transforms before mappings onto their output; mappings onto a transform output only after it is ACTIVE | `GOTCHAS.md` "Asynchronous work". Derived edges settle it per artifact (`runbook/connect-api-catalog.md` §5) |
| Work around `COUNT(DISTINCT)` with a `FROM (SELECT ... GROUP BY ...)` subquery | `APPROX_COUNT_DISTINCT`, or the DCSQL dialect | The default dialect refuses subqueries too (conflict 7) |

### 11. Deleting a stream while keeping its DLO (added 2026-10-21)

- **Older statement** (`runbook/computed-key-streams.md` §3): "`false` is required here: it preserves the DLO, its
  name, columns and every mapping, graph, segment and transform bound to it." Still holds for the Ingestion API and
  formula-key streams that runbook was written from.
- **Use instead for a Salesforce CRM connector stream whose DLO is mapped to a DMO:** the holder route. A keep-DLO
  delete of such a stream (sandbox, 2026-10-21) left the stream in `ERROR` and the DLO unreadable, and every DMO whose
  data access policy joined the affected DMO stopped answering queries until the mapping was moved to a holder DLO.
  Steps and recovery: `GOTCHAS.md` "Streams and connections". The CRM connector also allows one stream per object, so
  the replacement stream can only be created after the old one is gone.

### 12. CRM stream body and per-pair mapping delete (added 2026-10-27)

- **Older statements:** the CRM stream template sent `"fullRefreshIntervalDays": 7` and `sourceFields` entries with a
  `label`; `runbook/dmo-mapping.md` §6 called the per-pair field-mapping DELETE unverified and asked for a rehearsal
  first.
- **Use instead (production org, 2026-10-27):** `"fullRefreshIntervalDays": "NONE"` and `sourceFields` entries with
  only `name`, `dataType` and (DateTime) `format`; both older forms were refused on a Product2 stream. The per-pair
  DELETE removed exactly one pair and left the map `ACTIVE`. The older template values may still work for
  non-CRM stream types; they were not retested there.

### 13. Relationship body and Currency mapping (added 2026-10-29)

- **Older statements:** GOTCHAS gave the relationship POST body as flat keys (`sourceObjectName, sourceFieldName,
  targetObjectName, targetFieldName, cardinality, relationshipOwner`), and `runbook/dmo-mapping.md` listed "Number →
  Number or Currency" as compatible (MCP-session notes, not reproduced).
- **Use instead (sandbox, 2026-10-29, v66.0):** wrap relationships in `{"relationships": [ ... ]}`; the flat body was
  refused with `JSON_PARSER_ERROR Unrecognized field "sourceObjectName"` on 13 of 13 attempts and the wrapped body
  created all 13. A `Currency` DLO column maps only to a `Currency` DMO field; mapping it to `Number` was refused on
  two custom DMOs. Both ends of a relationship need a mapping before the relationship POST is accepted.

### 14. Who writes a stream formula (added 2026-11-01)

- **Older statement:** the "Which API owns what" table and `runbook/computed-key-streams.md` §3 said the runtime
  formula binding is written only by the Connect API stream create.
- **Use instead (pharma org sandboxes, 2026-10-30):** an additive `PATCH /ssot/data-streams/{name}` with
  `{"mappings": [{transformationFormula, targetFieldName, targetFieldReturntype}]}` also writes it. The new column
  filled on every row after the next run on seven Salesforce CRM streams. Changing an existing formula is still
  refused (GOTCHAS, `Could not Patch the dataStream`), and an ingested (non-formula) column added by PATCH to an
  Ingestion API stream still lands unbound.

### 15. Einstein Studio model create is not UI-only (added 2026-11-25)

- **Current (sandbox, 2026-11-25, API v68.0):** `POST /ssot/machine-learning/model-setups` creates the container,
  and `POST .../setup-versions` with `status: "Training"` starts training. Clustering was created and entered
  `Training` this way. The hosted Data 360 MCP tools are `d360_ml_model_setup_create` and
  `d360_ml_setup_version_create`. Steps and the clustering outcome shape: `runbook/predictive-models.md`.
- **Superseded:** `runbook/connect-api-catalog.md` listed machine learning as `configured-models`, `predict` and
  `alerts` with "no migratable artifact kind", and a missing `POST /ssot/machine-learning/model-setups` in the
  published spec (still absent in the v68.0 spec fetched 2026-11-25) was read as "create the model in the
  Einstein Studio UI". The spec gap remains; the call does not. `ENDPOINTS.md` is generated from that spec, so
  it has the same omission.
- **Unchanged:** batch prediction jobs, configured-model activation, and supervised model types were not run in
  that session. Do not invent their bodies from the clustering one.

## Related toolkits

- `../data360-reference/connect-api/` — the Connect REST OpenAPI spec and endpoint index. This toolkit records where
  live behaviour differs from it.
- `../data360-byoc-toolkit/` — Code Extensions (BYOC), the missing-zero decision-facts pattern, and code-extension
  teardown. Not repeated here.
- `../mc-next-toolkit/` — Marketing Cloud Next on Data 360: data graph personalisation in CMS emails, journey flows,
  test sends.
- `../data360-governance-toolkit/` — row-level security policies; note the `full refresh` lesson on CRM streams.

## Requirements

- Python 3 (standard library only) for the two scripts.
- One client-credentials External Client App per org with a run-as user holding Data Cloud Admin (see
  `runbook/rest-auth.md`). This is a different grant from the `sf` CLI's.
- `sf` CLI authenticated to each org with an explicit alias, for kit retrieve/deploy, flows and SOQL. Always pass
  `-o`; do not rely on a CLI default org.
- Data Cloud Architect permission set for deploying data kit components.


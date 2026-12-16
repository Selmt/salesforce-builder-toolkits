# Data 360 BYOC (Code Extension) Runbook

Custom Python (PySpark) running inside Data 360's own Spark compute via
[Code Extension](https://developer.salesforce.com/docs/data/data-cloud-code-ext/guide/use-custom-code.html).
A *script* package becomes a batch data transform; a *function* package becomes a
chunking strategy for a search index. Code never leaves the Salesforce trust
boundary, and each deployment passes a mandatory server-side security scan.

Platform status from a check of field reports on 2026-10-17 (reports from the Code
Extension product team and engineers, not yet reproduced with this toolkit):

- Functions for search-index chunking went GA around 2026-06-05, and generative
  model calls from Scripts went GA on 2026-07-09 (2026-10-17 review).
- Scripts can read Zero Copy sources; external callouts.
- Limits: a Script runs at most 12 hours, a Function at most 5 minutes; once
  enabled, Code Extension cannot be disabled; running code consumes compute
  credits.
- The setup page is now under Data Cloud Setup → Developer Tools.

This runbook is **client-neutral**. Replace example categories, source objects,
keys, org tags and schedules with the target client's values. Two worked
examples live in `../examples/`.

- **DMO-to-DMO decision facts** (missing-zero problem) → `examples/ABANDONED_BROWSE_DECISION_FACTS.md`
- **DLO-to-DLO heavy parse** (XML flatten, throughput) → `examples/PRODUCT_XML_PARSE.md`

---

## 1. When to use this pattern

### The decision-facts (missing-zero) problem

Use this pattern when a downstream decision engine (a Marketing Cloud Next flow
decision split, a segment, an activation filter) must combine conditions from
several one-to-many datasets **and absence has business meaning**. A missing
child row is not the same as a numeric zero.

A typical decision is:

```text
has qualifying behavior
AND has no purchase
AND has no cart activity
AND has not received the message
```

Tall aggregates (and Calculated Insights) usually contain one row per person and
category. If someone has no purchase in a category, there is **no category row**
to compare with zero. Downstream filters then evaluate "row not found," not
`purchase_count = 0`, and the condition silently fails. You cannot fix this by
adding a dimension to the CI — an absent value makes the condition *not-met*, not
*zero*.

**Fix:** materialize a one-to-one profile-extension DMO whose fields make absence
explicit (`0`) *before* the decision runs.

### When Code Extension is the right tool

Choose a Data 360 Code Extension when:

- several fact sources require independent joins and aggregations;
- a visual Batch Data Transform would be hard to review or reuse;
- rules should be configuration-driven and source-controlled;
- Spark-native processing is appropriate for the data volume;
- batch freshness is acceptable.

Prefer a **Calculated Insight** for a small, single-source aggregation. Since
August 2026 a CI can use the DCSQL dialect (`"queryDialect": "DCSQL"`), which
accepts CTEs and subqueries, so "the SQL needs a subquery" is no longer by itself
a reason to choose BYOC.
The missing-zero limit below applies to both dialects.

> **Caveat — explicit zeros.** A Calculated Insight cannot emit rows for absent
> keys: a person with no matching source row gets no CI row at all, not a row
> with `0`. If any decision split (or segment / activation filter) needs an
> explicit zero — the missing-zero problem — use the BYOC decision-facts pattern
> even when the aggregation is small. See §1 "The decision-facts (missing-zero)
> problem" and §2 "Output contract" above, and the worked example
> `examples/ABANDONED_BROWSE_DECISION_FACTS.md`.

Prefer a native **Batch Data Transform** when admins must own the logic visually. Do
**not** run one synchronous Data 360 query per journey member at high volume.

---

## 2. Output contract

Create one transform-output DMO with:

- one row per decision-universe member;
- one stable primary key;
- one foreign key to the profile / Unified Individual;
- scalar measures for every source × category combination;
- **zero rather than null** when no matching source row exists;
- a generated timestamp for freshness checks.

Use actual counts if the output is also an auditable aggregate. Use `0/1` flags
only when the sole contract is existence and consumers do not require counts.

### Table scoping: one job, one table

A dedicated output DMO per computation is the intended shape, not an accident.

- **One job owns one table.** Code Extensions write full-replace (`OVERWRITE`).
  Two independently scheduled calculations sharing one table would clobber each
  other's columns; append would duplicate universe rows and break the one-to-one
  grain the decision split relies on.
- **Reuse the pattern, not the table.** New use cases reuse this runbook, the
  config-driven rules, and the code skeleton — each stays isolated with its own
  schedule, rollback and blast radius.
- **Consolidate only when grain + cadence + owner all match.** Then one broad
  table computed by one job, each use case contributing a column group. Watch the
  DMO column limit.
- **Never go tall/EAV.** A skinny `(member, useCase, signal, value)` table
  reintroduces the missing-zero bug. The wide shape is load-bearing.

---

## 3. Architecture

```mermaid
flowchart LR
  Universe[Decision universe] --> Facts[One-to-one decision facts DMO]
  SourceA[Source A] --> AggA[Filter + aggregate to profile grain]
  SourceB[Source B] --> AggB[Filter + aggregate to profile grain]
  SourceC[Source C] --> AggC[Filter + aggregate to profile grain]
  AggA --> Facts
  AggB --> Facts
  AggC --> Facts
  Facts --> DataGraph[Data graph]
  DataGraph --> DecisionFlow[Decision flow / segment]
```

The universe is the **left side** of every final join. Each source is reduced to
one row per profile before it reaches that join.

---

## 4. Package layout

```text
code-extensions/<package>/
  .datacustomcode_proj/sdk_config.json
  requirements.txt            # empty when only PySpark + Data Custom Code SDK
  README.md
  payload/
    config.json               # DMO-to-DMO: author by hand, scan is not authoritative
    entrypoint.py             # embed rules as a constant; see §7
    files/
      decision_rules.json     # human-editable source of truth (also embedded)
  tests/
    test_entrypoint.py
```

Keep **client rules in the bundled JSON** and **transformation mechanics in
Python**. This makes the code reusable without hiding business logic in source.

See `../templates/` for a config, entrypoint, rules, transform-POST and
relationship-POST skeleton.

---

## 5. Spark implementation rules

1. Read either DLOs or DMOs in one script, **never both**.
2. Select required columns immediately.
3. Apply category and time filters **before** joins.
4. Normalize identifiers once, using Spark-native expressions.
5. **Avoid Python UDFs** — they are unsupported in the Data 360 runtime and fail
   at startup.
6. Aggregate each fact branch to profile grain **before** combining branches.
7. Start from the complete decision universe and **left-join** every aggregate.
8. Fill missing numeric values with **zero after the joins**.
9. Assert one output row per primary key.
10. Use `OVERWRITE` for a coherent batch snapshot unless incremental deletion
    semantics have been designed explicitly.

Avoid joining raw fact sources to each other — that creates a multiplicative
intermediate result and distorts counts.

**Prefix matching** (`LIKE 'prefix%'`): reproduce it as a fixed-length substring
equality, derive the length from the configured prefixes, and assert it is
uniform so a wrong-length prefix fails loudly rather than silently mis-matching.

**Regex over DOM parsers for XML.** In PySpark 3.5 `from_xml` is absent and
`xpath_string` re-parses the whole document on every call (cost linear in column
count — ~10x slower than `regexp_extract`; see `examples/PRODUCT_XML_PARSE.md`). Regex scans
linearly and a non-match yields NULL instead of taking the Spark task down like a
`SAXParseException` would.

---

## 6. DMO-to-DMO configuration

`script scan` is **not authoritative** for DMO-to-DMO packages. Author
`payload/config.json` by hand:

- `permissions.read.dmo` lists every input DMO;
- `permissions.write.dmo` lists every output DMO;
- `dataObjects` defines the complete output schema;
- every field declares `name`, `dataType`, and `isPrimaryKey`;
- the output name in code, permissions, and schema must match exactly;
- the data space must be explicit.

### Primary-key key qualifier (mandatory, non-obvious)

The primary-key field must declare `keyQualifierFieldName` pointing at **another
real field in the same schema**. Without it the transform POST fails fast with
`INVALID_INPUT: keyQualifierName cannot be null`; pointing it at an invented
`KQ_*` name that is not a field gives the same error.

The referenced field is consumed as the key-qualifier companion and is
re-provisioned as a `System` field — so **never point it at a field you also need
to query or join** (e.g. the Unified Individual foreign key, which must stay a
normal `Transform` field so it can be a relationship source).

Two safe shapes:

- make the natural one-to-one key (the Unified Individual id) the primary key and
  point its qualifier at a **redundant duplicate id column**, or
- keep a synthetic primary key and point its qualifier at a **dedicated throwaway
  text column**.

Verify provenance after creation with `GET data-model-objects/<dmo>`: declared
fields should be `creationType=Transform`; system columns and the PK's
key-qualifier companion are `creationType=System`. If your foreign key shows up as
`System`, you pointed the PK qualifier at it — fix the schema and recreate.

Use **Python 3.11** and **JDK 17**. Keep `requirements.txt` empty when the
package uses only PySpark and the Data Custom Code SDK supplied by Data 360.

---

## 7. Runtime constraints inside the Code Extension

The managed Spark Connect runtime is locked down, and several failures **only
surface once the job actually executes on-platform** — they pass every local
test:

- **Do not call `spark.conf.set(...)` on server-controlled properties.** Setting
  `spark.sql.session.timeZone` fails the whole job at startup with
  `PERMISSION_DENIED: ... write is not allowed by the server's security policy`.
  The runtime already runs in **UTC**, so rely on that default and pin timezones
  only in local tests.
- **Do not call `F.broadcast(df)` (or `.hint("broadcast")`) in joins (Dec 2026).**
  The managed Spark Connect runtime rejects `ResolvedHint` logical plan nodes
  under its security policy, failing on-platform even though local PySpark unit
  tests pass cleanly. Use plain `.join(...)` and let Catalyst / Adaptive Query
  Execution (AQE) choose the join strategy automatically.
- **Bundled data files are not reliably staged — embed configuration in code.**
  Even though `datacustomcode` zips the whole payload (including `files/`), the
  runtime stages the entrypoint but not the data files, so
  `client.find_file_path("<name>.json")` raises `FileNotFoundError` against
  `/mnt/customer-code`. Keep the config as an in-module constant (or a `load_*`
  that falls back to one), keep the JSON as the editable source of truth, and
  unit-test that the two never drift. *(Note: DLO-to-DLO packages in some orgs
  have staged `files/` successfully via `client.find_file_path` — the embed-and-
  fallback pattern is the safe superset that works either way.)*
- **Scrub `payload/__pycache__` before deploying.** The packager includes every
  file and running the unit tests regenerates the bytecode cache; a stale `.pyc`
  can ship alongside your corrected source.

### Diagnosing a failed run

Diagnosis is awkward. The transform's `lastRunErrorMessage` stays a generic
"Couldn't retrieve the last run error message", and `run-history` only gives
`processedRows`/`status`.

- The real Python traceback lands in the **`DataCustomCodeLogs__dll`** DLO, keyed
  by `DataCustomCodeName__c` — but that DLO is fed by a **periodic ingestion
  Flow**, so rows lag **~10–60 min** behind the run:
  ```sql
  SELECT Timestamp__c, Message__c FROM DataCustomCodeLogs__dll
  WHERE DataCustomCodeName__c='<name>' ORDER BY Timestamp__c DESC
  ```
- Platform-side **write** failures (bad identity/schema) do **not** appear there
  at all — those go to Data Cloud **platform logs**.
- With `OVERWRITE`, the target only publishes at the **end** of the job, so a
  target DLO/DMO at 0 rows during a run tells you nothing. A dead run is
  indistinguishable from a slow one from the client side. Treat a long silence as
  a reason to **cancel and bisect with a bounded slice**, not to keep waiting, and
  ask the platform team for the server-side error.

---

## 8. Headless (API-only) provisioning

The full DMO-to-DMO path works without the UI, over REST resources under
`/services/data/vXX.0/ssot/`. This is the supported toolchain flow
(`datacustomcode deploy`) decomposed so it can run in CI.

> **Official docs now exist.** Since October 2026 the Connect REST API
> documentation covers creating, deploying and running Code Extensions under
> **"Data Custom Code"**
>.
> The steps below (`data-custom-code` for the code, `data-transforms` for the
> transform that runs it) were worked out from the SDK before those docs were
> published. Compare request bodies and verbs against the "Data Custom Code"
> pages before building a new pipeline, and prefer the documented shape where
> they differ.

1. **Upload the code (Code Extension only).** `datacustomcode deploy` — or the SDK
   `create_deployment` → upload → `wait_for_deployment` — creates the Code
   Extension. Re-deploying the same name returns `409`, so upload once. If the
   transform step later fails, the Code Extension is already up; do not re-upload.
   Provisioning through the SDK spends ~10 min before a run can be triggered.

2. **Create the transform and let it provision the DMO — one POST.**
   `POST ssot/data-transforms` with `type: "BATCH"`, `dataSpaceName`, `label`,
   `name`, and a `definition` of `type: "DCSQL"` whose `manifest` has `nodes`
   (write objects), `sources` (read objects) and
   `macros.macro.byoc.arguments[0].name = <CodeExtensionName>`. Put the complete
   output schema in `definition.outputDataObjects`. The server **provisions the
   transform-type DMO from that schema**.
   - Do **not** pre-create the DMO with `POST ssot/data-model-objects`: that
     yields an external/profile DMO which is rejected as a transform output
     (`External data lake objects can't be used as output objects`).
   - The SDK builds this body from `config.json` (`_data_object_to_output` maps
     `keyQualifierFieldName` → `keyQualifierField`), so the simplest headless
     driver imports the SDK helpers and posts the result. Template in
     `../templates/data-transform-post.json`.

3. **Expect a long, blocking POST that still commits.** A *valid*
   `data-transforms` POST does heavy synchronous work; the HTTP call can block for
   several minutes and may look hung (or even return `500 INTERNAL_ERROR`). It
   commits server-side even if the client connection drops — do **not** kill and
   re-POST or you hit `The Data Transform API name already exists`. Fire it, then
   poll `GET data-transforms/<name>` and `GET data-model-objects/<dmo>` until the
   objects appear. *Invalid* bodies fail fast (~2s), so **a fast 4xx is a schema
   problem; a long block is success in progress.**

4. **Wait for `ACTIVE` before running.** After creation the transform is
   `PROCESSING` and flips to `ACTIVE` on its own within a couple of minutes.
   `actions/run` returns `Can't run ... because it's inactive` until then; there
   is **no `actions/activate` verb** (`actionUrls` exposes only `run`, `retry`,
   `cancel`, `refresh-status`). Note `status` (`ACTIVE`) describes the transform,
   not the run: a fresh transform is `ACTIVE` with `lastRunStatus: NONE`.

5. **Relate, then run.** `POST data-model-objects/<dmo>/relationships` (OneToOne
   to the Unified Individual DMO on the foreign-key field — which must be a
   `Transform` field, see §6), then `POST data-transforms/<name>/actions/run`.

6. **`lastRunStatus` is cached — refresh before you read it.** Reading the record
   in a poll loop reports `PENDING` indefinitely even while the job runs. Call
   `refresh-status` first, then GET:
   ```bash
   sf api request rest "/services/data/vXX.0/ssot/data-transforms/<name>/actions/refresh-status" --method POST
   sf api request rest "/services/data/vXX.0/ssot/data-transforms/<name>"
   ```

### Updating the code after the first deploy (full teardown required)

There is **no in-place code update**. `create_deployment` on an existing name
returns `409 DUPLICATES_DETECTED`, and the Code Extension **cannot be deleted
while a transform depends on it** (`409 DEPENDENCY_EXISTS`). A one-line fix
requires tearing the stack down and rebuilding, **in this order**:

1. `DELETE data-transforms/<name>` (frees the Code Extension dependency).
2. `DELETE data-model-objects/<dmo>` (the transform-type DMO does not cascade).
3. `DELETE data-custom-code/<name>` (now that nothing depends on it).
4. Re-upload the fixed code.
5. Recreate the transform (long blocking POST), wait `ACTIVE`, recreate the
   relationship, and run.

Each `DELETE` returns `204`/`404` and takes up to ~1 min to fully disappear —
poll a `GET` until it 404s before the next step. Keep the deletes idempotent.

### DLO output objects (DLO-to-DLO variant)

If the script reads and writes **DLOs** instead of DMOs, the output DLO must
already exist in the **same dataspace** as the input. Where the org does not
expose `MktDataLakeObject` as a deployable Metadata type, create it via
`POST ssot/data-lake-objects` using the **native input shape**:

- `dataspaceInfo: [{"name": "default"}]`
- `dataLakeFieldInputRepresentations: [...]`

Do **not** send the shorter read-representation alias `fields`, and do not omit
the dataspace. The API accepts the incomplete shape and can return an object that
says `ACTIVE`/`Hydrated` while **never registering a SQL table**; transforms then
stay `PENDING` with no start timestamp. Recreating with the native shape makes it
SQL-queryable within seconds. Generate field definitions from the code's own
output-column list so the DLO and code cannot drift.

### Teardown (DLO-to-DLO)

```bash
sf api request rest "/services/data/vXX.0/ssot/data-transforms/<name>" --method DELETE
# wait until GET 404s, then:
sf api request rest "/services/data/vXX.0/ssot/data-custom-code/<name>" --method DELETE
```

---

## 9. Testing

Local Spark tests should cover:

- every category and source;
- exact and prefix identifier matching;
- lower and upper time boundaries;
- null identifiers and unknown categories;
- duplicate bridge records;
- multiple source records mapping to one unified profile;
- a profile with no activity;
- a profile with activity but no qualifying behavior;
- actual counts greater than one;
- no null output measures; output-key uniqueness;
- **embedded rules match the bundled JSON** (drift guard).

Inject the "as of" timestamp into pure transformation functions — do not depend
on the wall clock. **Pin the whole test process to UTC** (`os.environ["TZ"]="UTC";
time.tzset()` and the Spark session timezone) so midnight-boundary windows behave
consistently across the OS, the session, and naive Python datetimes.

Benchmark a representative synthetic volume and inspect the physical plan for raw
fact-to-fact joins, unbounded pivots, Python evaluation, and unnecessary
shuffles. **Force materialization** with an aggregate over the extracted columns —
`select(...).count()` prunes the projection and the transform never runs
(observed 20x-too-optimistic estimates).

Local runs need `JAVA_HOME` on **JDK 17** (Spark 3.5 fails on JDK 23 with
`getSubject is supported only if a security manager is allowed`) and
`PYSPARK_PYTHON`/`PYSPARK_DRIVER_PYTHON` pointed at the **Python 3.11** venv.

---

## 10. Deployment checklist

1. Confirm the target org, username, org ID, and data space (read `.sf/config.json`).
2. Snapshot existing CIs, transforms, data graphs, segments, and flows.
3. Verify `DataCustomCode` and `MktDataTransform` are available and createable.
4. Validate the manual config with the installed SDK.
5. Upload the Code Extension with the CLI or Python SDK (one time per name).
6. Create the transform via `POST ssot/data-transforms`, letting it provision the
   output DMO (§8).
7. Poll until the Code Extension and transform become `ACTIVE`.
8. Run the transform and explicitly refresh run status.
9. Query the output DMO before creating downstream dependencies.
10. Create the DMO relationship, then a side-by-side data graph and flow.

Promote tested packages through a controlled path; do **not** build directly in
production. Treat a successful deploy as *provisioning*, not as a successful data
run.

> **Data kit caveat.** Deploying a data kit that contains a transform which
> depends on a Code Extension fails (known issue, September 2026). The workaround
> is to deploy the Code Extension, then import the transform JSON directly with
> `POST ssot/data-transforms` (§8)
>.
> Use a data kit for the rest of the package if you like, but expect to apply the
> Code-Extension-backed transform by REST. The earlier unqualified advice
> "Promote tested packages with Data Kits" is kept in the README under
> "Conflicting guidance".

---

## 11. Scheduling

```text
source ingestion
→ identity resolution
→ Code Extension transform
→ data graph refresh
→ segment or journey execution
```

The downstream flow must not evaluate a snapshot older than its source window.
Store a generated timestamp (`GeneratedAt__c`) and monitor its lag.

---

## 12. Validation

- output row count equals decision-universe cardinality;
- primary-key count equals total row count; duplicate-key query returns zero;
- all scalar counts are non-null and nonnegative;
- category totals reconcile to source SQL;
- fixture profiles route to expected decision branches;
- transform duration fits the scheduling window;
- the active flow still references only the intended graph;
- for multi-scope market-basket / affinity outputs (Global, industry, per-country), enforce a minimum co-occurrence pair floor (for example `Pair_Account_Count__c >= 5`) at query time so small country scopes with 1–2 pairs do not surface extreme noise lift spikes (2026-12-16);
- when consuming BYOC DMO rows from Apex (`ConnectApi.CdpQuery.queryAnsiSqlV2`), unescape HTML entities (`&amp;`) on text columns and parse integer metrics via `Decimal.valueOf(...).intValue()` to handle `0E-18` scientific notation (2026-12-16).

---

## 13. Rollback

Build side-by-side: new output DMO → new relationship → new data graph → cloned
downstream flow. Keep the old path intact until at least one full decision cycle
is reconciled. Rollback is then a **flow switch**, not a destructive rebuild.

---

## 14. Reuse checklist

- [ ] Decision universe defined.
- [ ] Source-to-profile join paths verified.
- [ ] Business absence represented as zero.
- [ ] Rules externalized from code (and embedded as a constant fallback).
- [ ] Time windows written as boundary tests.
- [ ] Branches aggregate before joining.
- [ ] Output key + relationship designed (PK qualifier points at a throwaway id).
- [ ] DMO schema matches the DataFrame exactly.
- [ ] Local tests + representative benchmark pass; embedded-rules drift test green.
- [ ] `__pycache__` scrubbed before zipping.
- [ ] No `spark.conf.set` on server-controlled properties.
- [ ] Independent code review completed.
- [ ] Sandbox run reconciled to source SQL.
- [ ] Side-by-side graph and flow validated.
- [ ] Schedule and rollback documented.

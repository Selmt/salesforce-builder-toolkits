# Agent Instructions — Data 360 BYOC (Code Extension)

Paste into a system prompt, `AGENTS.md`/`CLAUDE.md`, or a project rule when
building a Data 360 Code Extension. Full detail is in
`runbook/DATA360_BYOC_RUNBOOK.md`; toolchain in `SETUP.md`.

## What you are building

Custom PySpark that runs inside Data 360's Spark compute and materializes a
**one-to-one profile-extension table** so a downstream decision engine can read
explicit zeros instead of "row not found". A missing child row is NOT a numeric
zero — that is the bug this pattern exists to kill.

## Non-negotiables (these cause on-platform failures that pass local tests)

1. **Never call `spark.conf.set(...)` on server-controlled properties** (e.g.
   `spark.sql.session.timeZone`). The managed runtime rejects it with
   `PERMISSION_DENIED` and fails the whole job. The runtime is already UTC.
2. **Embed config in the entrypoint as a Python constant.** Bundled `files/` are
   not reliably staged; `client.find_file_path(...)` raises `FileNotFoundError`.
   Keep the JSON as the editable source of truth, load it with a fallback to the
   embedded constant, and add a unit test asserting the two match.
3. **Scrub `payload/__pycache__` before zipping** — the packager ships every file.
4. **No Python UDFs** — unsupported in the runtime; use Spark-native expressions.
5. **No `F.broadcast(df)` / `.hint("broadcast")` (Dec 2026)** — the managed Spark
   Connect runtime rejects `ResolvedHint` plan nodes under its security policy
   (passes local PySpark tests, fails on-platform). Use plain `.join(...)` and
   let Catalyst / AQE choose the join strategy.
6. **PK key qualifier is mandatory and points at a real, throwaway field.** The
   referenced field is re-provisioned as `System`; never point it at the Unified
   Individual FK (that must stay `Transform` to be a relationship source). Make
   the natural one-to-one id the PK, qualify it with a redundant duplicate id.
7. **Read DLOs→DLOs OR DMOs→DMOs, never mixed.** Same dataspace in and out.

## Build order

1. Confirm the org from `.sf/config.json`; state it before any write.
2. Snapshot existing CIs/transforms/graphs/segments/flows for rollback.
3. Author `payload/config.json` **by hand** for DMO-to-DMO (`scan` is not
   authoritative): read/write DMO permissions, full output schema, PK +
   `keyQualifierFieldName`, explicit dataspace.
4. Write `entrypoint.py`: select columns → filter (category + time) → normalize
   ids → aggregate each branch to profile grain → left-join onto the full
   universe → `fillna(0)` → assert one row per PK. Rules come from an embedded
   constant with JSON fallback.
5. Write local tests (categories, prefix/exact match, time boundaries, nulls,
   dup bridge rows, no-activity profile, counts>1, key uniqueness, rules-drift).
   Pin the process to UTC. Force materialization when benchmarking.
6. Deploy the Code Extension once (`datacustomcode deploy`). `409` on re-deploy =
   already uploaded; don't re-upload.
7. Create the transform with `POST ssot/data-transforms` — it provisions the
   output DMO from the schema. Do NOT pre-create the DMO.
8. The valid POST blocks for minutes (or 500s) but commits — **poll, don't
   re-POST**. A fast 4xx = schema bug. Wait for `PROCESSING → ACTIVE`.
9. Create the OneToOne relationship to Unified Individual, then run.
10. `refresh-status` before reading `lastRunStatus` (it's cached). Validate:
    rows == universe == keyed rows, no dup keys, no null/negative counts,
    reconcile to source SQL.

## Updating code = full teardown

No in-place update. `DELETE data-transforms/<name>` → `DELETE
data-model-objects/<dmo>` → `DELETE data-custom-code/<name>` → re-upload →
recreate → relate → run. Each delete takes ~1 min; poll a GET until it 404s.
Keep teardown idempotent.

## Diagnosing failures

`lastRunErrorMessage` is generic. Python tracebacks land in
`DataCustomCodeLogs__dll` (lags 10–60 min). Platform-side write errors go to Data
Cloud platform logs, not that DLO. With `OVERWRITE`, the target is empty until
the job ends — a dead run looks like a slow one; cancel and bisect rather than
wait.

## Do not

- Deploy straight to production — promote through a controlled path. A data kit
  that contains a Code-Extension-backed transform fails to deploy (known issue);
  deploy the Code Extension, then `POST ssot/data-transforms` with the transform JSON.
- Assume the endpoints here are the documented ones — check the official
  "Data Custom Code" Connect API docs first.
- Design a Script that may run longer than 12 hours, or a Function longer than
  5 minutes.
- Enable Code Extension in an org without the owner's agreement — once enabled it
  cannot be disabled, and running code consumes compute credits.
- Treat a successful deploy as a successful run — it's only provisioning.
- Go tall/EAV — the wide one-row-per-member shape is load-bearing.
- Join raw fact sources to each other — aggregate to grain first.

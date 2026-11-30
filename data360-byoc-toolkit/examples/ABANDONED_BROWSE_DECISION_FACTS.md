# Worked example — Abandoned Browse decision facts (DMO-to-DMO)

The canonical decision-facts case: replace four category-grained Calculated
Insights with one one-to-one DMO of explicit counts so an MCN flow can read
`count = 0` for absent categories. End-to-end via **headless REST**, run
succeeded. Use as the reference for depth, evidence, and the exact failures you
will hit.

## Problem

The active MCN flow's decision split ANDs four conditions per category:

```text
<Cat>BrowseCount >= 1
AND <Cat>PurchaseCount <= 0
AND <Cat>CartCount <= 0
AND <Cat>EmailCount <= 0
```

Each count came from a separate category-grained CI. If a person has no
purchase/cart/email row in a category, the CI has **no row** — so
`purchase_count <= 0` evaluated as "row not found" and the branch silently
failed. Adding a category dimension to the CI does not help: an absent value is
*not-met*, not *zero*.

## Solution

Code Extension `AbandonedBrowseDecisionFacts` materializes the supplied five-branch
`UNION ALL` SQL as **one row per Unified Individual** with 16 explicit counts
(4 categories × browse/purchase/cart/email) plus ids and a timestamp. The fifth
SQL branch — a universe select over the Unified Link — is why every individual
gets a row even with zero activity.

- Read pattern: **DMO-to-DMO** (8 input DMOs → 1 output DMO)
- Output DMO: `Abandoned_Browse_Decision__dlm`
- Categories: four product categories (`CatA`–`CatD` below)
- Universe: `UnifiedLinkssotIndividual{RULESET}__dlm` (several hundred thousand individuals)

### Source paths (each aggregated to profile grain before joining)

| Branch | Path | Window | Match |
|---|---|---|---|
| Browse | `WebsiteItemEngagement.IndividualId → UnifiedLink` | `[now-2d, now-1d)` | `ItemId` prefix-8 |
| Purchase | `SalesOrderProduct → SalesOrder → Account(CrossSourceAccountId) → AccountContact → UnifiedLink` | `PurchaseOrderDate >= now-2d` | bare Material ID (exact) |
| Cart | `ShoppingCartProductEngagement.IndividualId → UnifiedLink` | `>= now-2d` | `ProductId` prefix-8 |
| Email | `EmailEngagement.IndividualId → UnifiedLink` | none ("ever") | `SEND_STATUS` + email name |

### PK / key-qualifier design (the non-obvious part)

- `UnifiedIndividualId__c` is the **primary key** → stays `creationType=Transform`
  → can be the source field of the OneToOne relationship to Unified Individual.
- Its mandatory `keyQualifierFieldName` points at `DecisionFactId__c`, a
  **redundant duplicate** of the same id, which the platform re-provisions as a
  `System` key-qualifier companion.
- Both columns carry the Unified Individual id; the duplicate exists only to
  satisfy `keyQualifierName cannot be null` without burning the FK.

## Provisioned state (headless via REST — RUN SUCCEEDED)

- Code Extension `AbandonedBrowseDecisionFacts` **v1.0.2**, `Active`.
- Transform `AbandonedBrowseDecisionFacts`, `ACTIVE` (created by `POST ssot/data-transforms`).
- Output DMO created by the transform — 23 fields (19 `Transform`; `DataSource__c`,
  `DataSourceObject__c`, `InternalOrganization__c`, `cdp_sys_SourceVersion__c` and
  the `DecisionFactId__c` companion as `System`).
- Relationship `UnifiedIndividualId__c → UnifiedssotIndividual{RULESET}__dlm.ssot__Id__c`,
  OneToOne, `ACTIVE`.
- Run `SUCCESS` — a few million `processedRows`, ~644s. Output holds **one row per
  Unified Individual** (the full universe).
- Validation: `total_rows == keyed_rows == universe size`; no duplicate keys; no
  null/negative counts; known fixture returns exactly one row.
- Data graph + MCN flow: intentionally not wired (per request at the time).

## The two runtime bugs (both passed local tests, both cost a full teardown)

`v1.0.0` and `v1.0.1` were `SUCCESS`-on-deploy but `FAILURE`-on-run. The
`lastRunErrorMessage` was generic; the real tracebacks were in
`DataCustomCodeLogs__dll` (which lagged ~10–60 min behind each run).

1. **`spark.sql.session.timeZone` is not writable.** `main()` pinned it to UTC;
   the managed Spark Connect runtime rejected the write with
   `PERMISSION_DENIED: ... write is not allowed by the server's security policy`
   and failed the job at startup. Removed — the runtime is already UTC; only the
   local tests pin it.
2. **Bundled data files are not staged.**
   `client.find_file_path("decision_rules.json")` raised `FileNotFoundError`
   against `/mnt/customer-code` even though `files/decision_rules.json` was in the
   deployment zip. Fixed by embedding the rules as `EMBEDDED_RULES` in
   `entrypoint.py`; `load_rules` falls back to it, the JSON stays the editable
   source of truth, and a unit test asserts the two never drift.

Each fix required a full teardown (`DELETE` transform → DMO → Code Extension →
re-upload → recreate → relate → run) because the SDK cannot update a Code
Extension in place and refuses to delete one while a transform depends on it.
Also had to `rm -rf payload/__pycache__` before zipping — the packager ships
every file and running the unit tests regenerates the cache.

## The headless POST behaviour that looked like a failure

The valid `POST ssot/data-transforms` blocked for **several minutes** (once
returned `500 INTERNAL_ERROR`) — but committed server-side. Re-POSTing gave
`The Data Transform API name already exists`. The right move was to poll
`GET data-transforms/<name>` and `GET data-model-objects/<dmo>` until they
appeared and went `PROCESSING → ACTIVE`. Invalid bodies (e.g. missing PK key
qualifier) failed fast with a 4xx. **Fast 4xx = schema bug; long block = success
in progress.**

## Reconciliation vs the four wide CIs (BYOC is the source of truth)

Same 16 counts, built as one BYOC DMO vs four "wide" CIs, same universe
(identical row counts). **Every non-windowed / zero-activity measure ties out
exactly** (all Purchase 0=0, all Email 0=0, CatA Cart 23=23). **Only windowed
measures with real activity differ** (CatA Browse 88 vs 21, CatB Browse 50
vs 13, CatD Browse 1 vs 2, CatD Cart 20 vs 30).

Root cause proven by drilling to individuals: BYOC uses a **reproducible
calendar-day window** `date_sub(to_date(now()),N)`; the CIs use
`date_sub(now(),N)`. Individual A has 44 raw CatA events on the target day (44
distinct IDs, verified) → **BYOC=44, CI=9**; individual B has 4 → **BYOC=4, CI=4**.
**No single valid point-in-time window reproduces the CI output** (A's 9
needs an afternoon window, B's 4 needs the morning/calendar window), and a
**fresh CI recompute did not change it** — the CIs' rolling `now()` + incremental
materialization yield a temporally-incoherent snapshot. BYOC counts reproduce
exactly from raw source; CI counts do not.

**Reusable rule:** reconcile by reproducing from the **raw base facts**, not
CI-vs-CE totals. The count that can't be reproduced under any valid window is the
one to distrust. Use `date_sub(to_date(now()),N)` for deterministic windows.

### Other deltas checked

- **`ssot__Individual__dlm` existence join — equivalent, no change.** The live
  CIs join `ssot__Individual__dlm` before engagements; this transform joins
  directly on the Unified Link. Reconciliation proved equivalence (CatA browse
  88 via both paths), so the extra join is unnecessary.
- **Email "ever sent" vs "last 30 days".** The category decisions use
  `*EmailCount__c` (SEND_STATUS, ever). Confirm the live suppression branch keys
  on *ever sent*, not the CI's `last30d`, before cutover.

## Files in the source project

Typical files in a full project (not part of this toolkit):
- `code-extensions/<package>/` — payload, tests, README
- `d360-rest/<setup driver>.py` — status / relationship / run / validate driver
- a client-neutral write-up of the decision-facts pattern (this toolkit's runbook
  is the generalized version)
- the full client-specific record

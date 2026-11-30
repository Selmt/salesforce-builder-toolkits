# Data 360 cost & billing reference

How Data 360 (Data Cloud) consumes credits, so you can cost a Code Extension
(BYOC), a native Batch Data Transform, a Calculated Insight, and the other
pipeline/segmentation meters **before** you build. Client-neutral; plug in your
own run numbers.

Source of truth for actuals is always the org's **Digital Wallet** (active
consumption cards, credits available, credits consumed per usage type). The
numbers below are the *rate card multipliers*; the price per credit is set by the
customer contract.

- Rate card: *Data Cloud Platform Services* (Nov 2025) and the *Agentforce &
  Data 360 Flex Credits Rate Card*.
- Docs: [Billing Considerations for Code Extension](https://developer.salesforce.com/docs/data/data-cloud-code-ext/guide/), [Data Services Billable Usage Types for Data 360](https://help.salesforce.com/s/articleView?id=sf.c360_a_data_usage_types.htm&type=5), About Digital Wallet.

## Which wallet pays

- **Data Services credits** are consumed first if the contract includes them; on
  exhaustion you pay the Data Service overage rate for the rest of the term.
- **Flex Credits** are consumed **only when the org has no Data Services
  credits** for that usage type.
- Some licenses/editions (e.g. Data 360 Profiles, Agentforce 1 Edition) do **not
  meter** some usage — check the license docs.
- **Production has monthly volume tiers** (Flex): the multiplier drops as monthly
  consumption climbs (e.g. 40 → 32 → 16 → 8), resetting on the 1st.
  **Sandbox has no tiering** (flat, lower multiplier).

## Rate card — Data 360 usage types (Nov 2025)

Multiplier = credits consumed per unit. "Batch / Streaming" split shown where it
applies.

| Category | Usage Type | Unit | Prod | Sandbox |
|---|---|---|---|---|
| Connect/Harmonize/Unify | Internal Data Pipeline | per 1M rows processed | Included (0) | Included (0) |
| | (External) Data Pipeline | per 1M rows | 2,000 batch / 5,000 str | 1,600 / 4,000 |
| | **Data Transforms** (native) | per 1M rows processed | **400 batch** / 5,000 str | 320 / 4,000 |
| | Unstructured Data Processed | per 1 MB | 60 | 48 |
| | Intelligent Processing | per 1 MB | 750 | 600 |
| | Data Federation / Sharing Rows Accessed | per 1M rows accessed | 70 | 56 |
| | Data Share Rows Shared (Data Out) | per 1M rows shared | 800 | 640 |
| | Private Connect Data Processed | per 1 GB | 500 | 400 |
| | Profile Unification | per 1M rows processed | 100,000 | 80,000 |
| E2E Real-Time | Sub-second Real-Time Events | per 1M events+API+actions | 70,000 | 56,000 |
| Analyze & Predict | **Calculated Insights** | per 1M rows processed | **15 batch** / 800 str | 12 / 640 |
| | Inferences | per 1M inferences | 3,500 | 2,800 |
| Act | Data Queries | per 1M rows processed | 2 | 1.6 |
| | Streaming Actions (incl. Lookups) | per 1M rows processed | 800 | 640 |
| Segmentation & Activation | Segment Rows Processed | per 1M rows processed | 20 | 16 |
| | Batch Activation | per 1M rows processed | 10 | 8 |
| | Activate DMO – Streaming | per 1M rows processed | 1,600 | 1,280 |
| **Compute** | **Code Extension** | **per Compute Unit** | **40** | **32** |

## Code Extension (BYOC) — the Compute meter

**A batch data transform created from a Code Extension is metered ONLY under the
Code Extension usage type — never under Data Transforms.** (So don't double-count,
and don't use the 400/M rows Data Transforms rate for a BYOC transform.) Internal
pipeline read/write of DLOs/DMOs is Included (0).

Unit = **Compute Unit**. Rate: **40 credits/CU (Prod), 32 (Sandbox)**.

Compute size → Compute Units per hour:

| Size (CLI) | Rate-card name | CU/hour |
|---|---|---|
| `CPU_L` | Standard - Large | 4 |
| `CPU_XL` | Standard - X-Large | 8 |
| `CPU_2XL` | Standard - 2X-Large | 16 |
| `CPU_4XL` | Standard - 4X-Large | 32 |

Each size up doubles vCPU + memory (and CU/hr).

### Formula

```
Compute Units = Total Compute Time (hours) × (CU/hour for the size)
credits       = Compute Units × (40 Prod | 32 Sandbox)
```

### The gotchas that change the number

- **Total compute time ≠ wall-clock.** Billing uses *total compute time = the sum
  of run time across all underlying (parallel) components*. Because the job runs
  components in parallel, **total compute time can be GREATER than the
  start-to-finish duration** you see in `run-history.duration`. So the
  run-history duration is a **floor**, not the billed amount — reconcile against
  Digital Wallet for the true figure.
- **Rounding:** total compute time < 1 min rounds **up to 60 s**; ≥ 1 min bills in
  **1-second increments** (5 min 1 s bills as 5 m 1 s, not 6 m).
- **OVERWRITE = full rescan every run.** Cost is flat per run (proportional to the
  whole input, not the daily delta), because the write mode reprocesses
  everything.
- **Parallel model meters.** If a Code Extension *function* invokes a model, you
  pay **in parallel**: Inferences (predictive) or Prompt meters (generative), on
  top of compute. Not applicable to a pure data transform. Generative model calls
  from *Scripts* went GA on 2026-07-09 (2026-10-17 review; GA date as
  reported, no single permalink recorded), so a script that calls a model pays
  the Prompt meters in parallel as well.
- **Run-time ceiling.** A Script runs at most 12 hours and a Function at most
  5 minutes (product team),
  which caps the wall-clock (not the total compute time) of a single run.
- **Local runs hit Data Queries.** When a CE batch transform script runs *locally*
  and queries DLOs/DMOs via the Data Query API, that reads the **Data Queries**
  meter (2/M Prod). In-platform runs do not.
- **Chunking (search-index) functions** bill while active **plus 1 hour of standby**
  after each execution; a new request resets the timer. Only relevant to
  function/chunking packages, not batch transforms.

### Worked example — one-to-one decision-facts transform (`CPU_L`)

Real runs of a full-universe decision-facts transform (a few million rows
processed → one output row per Unified Individual), size `CPU_L` (4 CU/hr):

| Start-to-finish | CU (floor) | Prod credits (×40) | Sandbox (×32) |
|---|---|---|---|
| 476 s (0.1322 h) | 0.529 | **21.2** | 16.9 |
| 644 s (0.1789 h) | 0.716 | **28.6** | 22.9 |

These are **floors** (wall-clock used as compute time). Projection at 1 run/day,
Prod: ~640–860 credits/month, ~7.7k–10.4k/year — before the parallel-component
uplift. Confirm against Digital Wallet.

**Cost levers:** compute size (more CU/hr but often less time — not linear, so
benchmark both), run frequency, and script efficiency (filter early, select
narrow, avoid fact-to-fact joins).

## Native Data Transforms (no code) — rows meter

Only when the transform is **not** Code-Extension-backed. **400 credits / 1M rows
processed (Prod batch)**, 320 Sandbox; streaming 5,000 / 4,000.

## Calculated Insights — rows meter

**15 credits / 1M rows processed (Prod batch)**, 12 Sandbox; streaming 800 / 640.
"Rows processed" = rows **scanned during computation** (the join input volume),
**not** the output row count. A CI with heavy multi-table joins can process far
more rows than it emits — cost tracks the scan, so filter early in the CI SQL too.

## Choosing BYOC vs CIs vs native transform, on cost

- **Code Extension**: pay for **compute time × size**, independent of row count.
  Wins when the logic is complex/consolidated (one object, many columns) and the
  compute is short; a single `CPU_L` run of a few minutes is tens of credits.
- **Calculated Insights**: pay for **rows scanned**. Wins for light,
  single-source aggregations (unless a decision needs explicit zeros for absent
  keys — CIs can't emit those; see the runbook §1); can get expensive when the CI joins several large
  tables (rows processed ≫ rows out) and when you need N separate CIs, each
  rescanning the universe.
- **Native Data Transform**: **400/M rows** is 26× the CI rate (15/M) and is
  rows-based like CIs — usually the most expensive of the three for large scans;
  prefer it only when admins must own the logic visually and volumes are modest.

Rule of thumb: **compute-metered (BYOC) cost is flat in row count; rows-metered
(CI / native transform) cost is linear in rows scanned.** At high universe
volumes with heavy joins, a single BYOC transform is often cheaper than several
wide CIs; at low volumes or single-source aggregates, CIs win and avoid the
custom-code toolchain — provided no decision needs an explicit zero for an
absent key. Always confirm with Digital Wallet on real data.

### Worked comparison — 4 wide CIs vs 1 Code Extension (same 16 counts)

Real reconciliation on the Abandoned Browse decision-facts use case: the same 16 category
counts, built two ways — one Code Extension DMO vs four "wide" CIs
(browse / purchase / cart / email), each one row per Unified Individual.

The CI approach's cost is dominated by a **driving chain that every CI
re-scans**: `UnifiedIndividual` + `UnifiedLink` + `Individual` (each roughly
the universe size *U*) ≈ **3U rows per CI**, ×4 CIs ≈ 12U rows of *redundant*
scanning, plus the Purchase CI dragging in `Account` (≈ 3U). Estimated
rows-processed per daily refresh ≈ 17U.

| Approach | Prod credits / daily run |
|---|---|
| 4 wide Calculated Insights | **≈ 102** (range 102–154) |
| 1 Code Extension (`CPU_L`, floor) | **≈ 21–29** |

**The Code Extension is ~3.5–5× cheaper here**, and the gap *widens* as the
Unified Individual population grows: CI cost scales with the re-scanned driving
chain (× number of CIs), while CE cost scales only with compute time and reads
each source once.

Reusable lessons:

- **N wide CIs re-scan the shared universe N times.** Rows-metered cost ≈
  N × (universe driving-chain scan) + per-CI fact scans. Consolidating into one
  compute-metered BYOC job that reads each source once removes the N× penalty.
- **Add date/category predicates inside CIs too** — an unfiltered fact join (e.g.
  `Account`/`AccountContact` with no date filter) is scanned in full every run.
- **No rows-processed metric is exposed via the Connect REST API** (all CI
  run-history/usage endpoints 404); estimate from source `COUNT(*)` and reconcile
  against **Digital Wallet**. Largest uncertainty: whether billing counts input
  *scans* vs join *output* — if output-based, CI cost drops toward ~30–40/day,
  still above the CE floor.

## Quick cost calculators

```
# Code Extension (per run)
credits = (compute_time_seconds / 3600) * CU_per_hour * rate
        # CU_per_hour: L=4, XL=8, 2XL=16, 4XL=32 ; rate: 40 Prod / 32 Sandbox
        # compute_time >= wall-clock (parallel); <60s rounds up to 60s

# Calculated Insight / native transform (per run)
credits = (rows_processed / 1_000_000) * rate
        # CI: 15 Prod / 12 Sandbox ; native transform: 400 Prod / 320 Sandbox
```

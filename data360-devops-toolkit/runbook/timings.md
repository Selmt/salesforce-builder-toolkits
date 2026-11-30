# Timings

Wall-clock measurements from org-to-org work, July–October 2026, sandboxes and one production org. Machine time only;
investigation is excluded and is usually the larger cost: the deploys are fast, the diagnosis is not.

## Creates and runs

| Operation | Time | Notes |
|---|---|---|
| Calculated insight create over REST | ~21 s | Then ~20 s from PROCESSING to ACTIVE for a simple CI |
| Data graph create | 80–120 s | `creating` → `Inprogress` → `Ready` |
| DMO relationship create | ~60 s | CREATING → ACTIVE, key or non-key target |
| `KQ_` column after a relationship POST | 20–40 s | Disappears immediately when the last relationship is deleted |
| `KQ_` mapping pairs back-filled after designation | seconds to minutes | No write needed |
| Segment PATCH settling | a few minutes | `PROCESSING` → `COUNTING` → `ACTIVE` |
| Ingestion API record to visible row | seconds in one org; >10 min in another | Org-dependent |
| Readiness barrier budget between dependent writes | 180 s default | Shared across one barrier |
| Transform `retry` false success | ~11 min until ERROR | The verdict is in platform logs 1–2 s after the 201 |
| A stream stuck in PROCESSING | gave up after 9 min | Built by hand instead |

## Data kits

| Operation | Time | Notes |
|---|---|---|
| Kit phase 1 (`sf project deploy`) | ~5 s | Templates only |
| Kit phase 2, six segments | ~6 min | 5 ACTIVE, 1 ERROR |
| Kit phase 2 failure report lag | >5 min | All components visible within ~90 s; the job reported failure five minutes later |
| Data graph kit phase 2 | ~15 s to fail | All four rejected; direct POST then worked |
| Wrong-`connectorType` bundle attempt | ~90 s each | `EXTERNAL` on an ingest Databricks bundle |
| Eight-stream file-upload bundle | >200 s | Still `Running` at 200 s, then completed |
| Snapshot of 47 kit manifests | 13 min | 44 captured, 3 managed-package kits refused |
| `DELETE /ssot/data-kits/{kit}` | ~1 s | Synchronous 204 |
| Metadata listing lag after a kit delete | 13 s (`DataSourceObject`) to ~5 min (`DataCalcInsightTemplate`) | Re-check before calling anything a leftover |

## Full runs and planning

| Operation | Time | Notes |
|---|---|---|
| Full environment deploy, mapping tier onwards | 1–2 hours | Several internal passes; use `tmux` |
| `select` drift scope, full org | ~300 s | Rebuild scope ~90 s |
| `select` drift scope, wiped target | ~150 s | Rebuild scope ~84 s |
| Stream listing with `includeMappings=true` | 68 s | 31 s without, for the same 51 names |
| Second walk of a short-read listing | 56–66 s | Largest single cost in scoping |
| Dependency-oracle calls for identity resolution | 8–154 s | Same org, same day; cache 24 h |
| Live selftest against both orgs | a few minutes | |

## Teardown

| Operation | Time | Notes |
|---|---|---|
| Teardown plan build over a whole org | 97–145 s per build | Paid five or more times per run; scope the plan |
| Stream `DELETING` before settling | 1–3 min | Can revert to ERROR |
| Connection `DEPENDENCY_EXISTS` after its streams go | 1–2 min | |
| Settle after an accepting pass | 90–240 s | Never after a pass of pure refusals |
| One long settle that freed nine DMOs | 70 min | First ask afterwards accepted all |
| Full rehearsal-org teardown | ~1 hour | Mostly settles; two runs were killed during planning |
| Code Extension artifact delete (BYOC) | ~1 min each | See `../data360-byoc-toolkit/` |

## Budgeting advice

- Do not size a deployment window on when components appear; size it on when the job reports a terminal state.
- Book the person who makes key qualifier designations for the middle of the run day, between the two halves.
- Budget most time for verification code: four separate checks once returned confident wrong answers, and each cost
  more than the deploy it was checking.

# Worked example — product XML parse (DLO-to-DLO, throughput-bound)

A different shape of BYOC: not decision facts, but a **heavy per-row parse** that
flattens GDSN product XML into a wide DLO. Included because it surfaced the
throughput, DLO-provisioning, and "what a failing run looks like from outside"
lessons that the runbook §5/§7/§8 generalize.

## Problem

`Product_XML_Source__dll.src__c` holds a GDSN product document per row (from a
product data hub). The
business needs it flattened into **108 columns** on a queryable DLO.

- Read pattern: **DLO-to-DLO** (`Product_XML_Source__dll` → `Product_Parsed__dll`)
- Code Extension / transform: `ProductXmlParse`, `CPU_M`
- Target PK: `product_id__c`

## Why regular expressions, not an XML parser

Three approaches measured on the same 108 columns:

| Approach | ms/row (cluster) | Outcome |
|---|---|---|
| Python UDF | — | **unsupported in Data 360**, fails at startup |
| `xpath_string` | 715 | ~100h for the source; a run was abandoned after 8.5h |
| `regexp_extract` | 70 | **10.2× faster**, in use |

`xpath_string` re-parses the whole document on every call, so cost is linear in
column count. `from_xml` would parse once into a struct but the runtime is
**PySpark 3.5** and does not have it. Regex scans linearly.

Correctness was checked against an ElementTree implementation of the same field
map: zero differences over 324 values. Two things a real parser handles for free
are explicit in the regex code: opening tags carry attributes
(`<sapMaterial occ="...">`) so tags can't be matched literally, and entities are
decoded with `&amp;` **last** so `&amp;lt;` doesn't collapse to `<`.

**Side benefit:** `xpath_string` throws `SAXParseException` on a malformed doc and
takes the whole Spark task down; a non-matching regex yields NULL. One bad
document can no longer fail the batch.

## Benchmarking trap

Timing with `select(...).count()` gave an estimate **20× too optimistic** — Spark
prunes the projection and the extraction never runs. Force materialization with an
aggregate over the extracted columns, or time the write.

## What a failing run looks like from outside

The first full attempt failed on **expired Azure SAS URLs** while fetching the
last of 417 result chunks. None of that was visible client-side:

| Signal | What it showed |
|---|---|
| `lastRunStatus` | `IN_PROGRESS` for 8.5h — and still `IN_PROGRESS` after it had failed |
| `DataCustomCodeLogs__dll` | one line, a debug note about `sdk_config.json` |
| target DLO | 0 rows, because `OVERWRITE` only publishes at the end |

A dead run is indistinguishable from a slow one from this side, and the root
cause was platform-side. Lesson: treat a long silence as a reason to **cancel and
bisect with a bounded slice**, and ask for the server-side error rather than
inferring one. `PARTITIONS` in the entrypoint exists because of this: without a
shuffle between read and extraction, chunks are consumed at parse speed and later
SAS URLs go stale.

## DLO provisioning — the native-shape gotcha

This org exposes `MktDataTranObject` but **not** `MktDataLakeObject` as a
deployable Metadata type, so the target DLO was created via
`POST ssot/data-lake-objects`. The create payload **must** use the native input
properties:

- `dataspaceInfo: [{"name": "default"}]`
- `dataLakeFieldInputRepresentations: [...]`

Do **not** send the read-representation alias `fields`, and do not omit the
dataspace. The API accepts the incomplete shape and returns an object that says
`ACTIVE`/`Hydrated` **while never registering a SQL table** — transforms then stay
`PENDING` with no start timestamp. This happened to all three product child objects;
they became SQL-queryable within ~6s after being recreated with the native shape.
Field definitions were generated from the parser's own `output_columns()` so the
DLO and code cannot drift. Data 360 added five system fields on creation
(`KQ_product_id__c`, `DataSource__c`, `DataSourceObject__c`, `InternalOrganization__c`,
`cdp_sys_SourceVersion__c`), bringing the object to 113 fields.

## Run / status / teardown quirks (DLO-to-DLO)

```bash
# run
sf api request rest "/services/data/v66.0/ssot/data-transforms/ProductXmlParse/actions/run" --method POST

# lastRunStatus is CACHED — refresh, then read, or you poll PENDING forever
sf api request rest "/services/data/v66.0/ssot/data-transforms/ProductXmlParse/actions/refresh-status" --method POST
sf api request rest "/services/data/v66.0/ssot/data-transforms/ProductXmlParse"

# teardown — order matters (409 DEPENDENCY_EXISTS otherwise)
sf api request rest "/services/data/v66.0/ssot/data-transforms/ProductXmlParse" --method DELETE
# wait until the GET 404s, then:
sf api request rest "/services/data/v66.0/ssot/data-custom-code/ProductXmlParse" --method DELETE
```

`status` (`ACTIVE`) describes the transform, not the run — a fresh transform is
`ACTIVE` with `lastRunStatus: NONE`. SDK deployment spends ~10 min provisioning
before a run can be triggered. Runtime output lands in `DataCustomCodeLogs__dll`
keyed by `DataCustomCodeName__c`, a few minutes behind the job.

## Deployed state (reference)

| | |
|---|---|
| Code extension | `ProductXmlParse` · Script · `CPU_M` · `Deployed` |
| Data transform | `ProductXmlParse` · BATCH · dataspace `default` · `ACTIVE` |
| Target DLO | `Product_Parsed__dll` · PK `product_id__c` |
| Last run | `SUCCESS` · 1000 rows, several markets (capped by `ROW_LIMIT`) |

## Files in the source project

Typical files in a full project (not part of this toolkit):
- `code-extensions/<package>/` — the parser payload
- `docs/code-extension-setup.md` — toolchain, verified org state, teardown, creds
- `docs/data360-api-access.md` — ECA / MCP / REST access patterns
- `scripts/<child schema generator>.py` — generates the native-shape DLO create payload

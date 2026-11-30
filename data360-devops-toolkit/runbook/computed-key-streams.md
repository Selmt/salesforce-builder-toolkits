# Streams with a computed (formula) primary key

Proven August–September 2026 on a sandbox, preprod and production. Applies to Ingestion API streams (and any stream
validated against a connector schema) whose primary key, or any key column, is a formula rather than an ingested
field.

**Composite primary keys are allowed** (2026-11-13, confirmed in the UI by the toolkit owner while creating a
Snowflake stream in a pharma sandbox): the New Data Stream wizard lets you mark several source columns as the primary
key. Prefer that over a formula key when the stream is built in the UI. Read-back of a seven-column composite key
on a zero-copy Snowflake stream (`GET /ssot/data-lake-objects/{name}`, 2026-11-13): every key column carries
`"isPrimaryKey": true`, each gets its own key qualifier field `KQ_<column>__c`, there is no generated key field, and
the stream's `primaryKeys` is null. Key columns may be Number (`year__c`) as well as Text. Rows with an empty key
column are kept (175,761 of about 3 million rows had an empty value in one key column), and query metadata reports
the key columns as `nullable: false`. Field names on that UI-built stream were lower-cased (`SalesOrganizationCode`
→ `salesorganizationcode__c`). **Over REST it works too** (2026-11-13): a zero-copy Snowflake stream created with
four `isPrimaryKey: true` columns and no custom formulas went ACTIVE within a minute, with row count equal to
distinct-key count; payload in `templates/zero-copy-composite-key-stream-post.json`. The older
statement "Data 360 has no composite primary key" is wrong; the API error `A Data Lake Object can have only one
primary key field` comes from a `PATCH data-lake-objects` on an existing object and does not mean a stream cannot be
created with a composite key. Where a stream has to be built over REST with one key field, a formula key is still an
option, for example:

```
Composite_Key = sourceField['recipientId'] + '_' + sourceField['accountId']
```

Do not build the key from the system formula field `DataSource__c`. A primary key that includes it is "not fully
supported", and it was an open issue in October 2026. Use ingested
source fields only.

**Rule: create the landing object (DLO) first, then create the stream adopting it. Never let the stream mint its own
landing object.**

## 1. Why the ordinary create fails

`POST /ssot/data-streams` with a `dataLakeObjectInfo` block asks the platform to mint the landing object, and it
validates the primary key against the connector's event schema. A computed key is absent from the event payload by
construction, so the create is refused:

```
BAD_REQUEST  Unable to create a data-stream.
Illegal argument for data stream creation: <connection_name>.
```

The message names the base name, not the key, and the same sentence is returned for a missing data space or
connection.

Do not key on an ingested column instead. Keying on one part of a composite (for example `recipientId`) makes UPSERT
collapse a recipient's several relationships into one row, and it cannot be fixed afterwards: `PATCH
data-lake-objects` answers `A Data Lake Object can have only one primary key field`; `PATCH data-streams` answers 200
and changes nothing.

Do not add the computed column to the event schema either. The create then collides with the formula; dropping the
formula lets it through, but you get a different stream whose callers must now send the key. A schema PUT only
widens: removing the column later fails and leaves it, so this is a one-way change to the connection's contract.

**Formulas are invisible over REST.** `GET /ssot/data-streams/{name}` reports `mappings: []` for these streams in
every org. Extract formula text from `DataSourceObject` metadata (Metadata API retrieve) before touching anything.

## 2. The route that works: pre-create and adopt

```
1. POST  /ssot/data-lake-objects                 seed: primary key (+ event date for Engagement), in a data space
2. PATCH /ssot/data-lake-objects/<name>__dll     widen with the remaining columns
3. POST  /ssot/data-streams                      existingDataLakeObjectInfo naming the DLO, all pairs explicit
4. Read back until ACTIVE; watch for a background CREATE_FAILED
```

Handing the create an existing landing object via `existingDataLakeObjectInfo` (instead of `dataLakeObjectInfo`)
means the connector schema is never consulted for the key. Templates: `templates/dlo-seed-post.json` and
`templates/stream-adopt-existing-dlo.json`.

Five things that each caused a failure before they were found:

1. **Create the DLO in a data space at create time.** `PATCH` refuses `dataSpaceInfo` and `dataspaceInfo`
   (`JSON_PARSER_ERROR`), so a missing data space costs a delete and rebuild. An object outside every data space is
   invisible to mappings and segments.
2. **The create name is bare.** `POST /ssot/data-lake-objects` rejects `My_Object__dll` with `INVALID_INPUT "must not
   contain two consecutive underscores"`. The same object is then read and patched as `My_Object__dll`.
3. **Two-phase build.** One POST carrying every column dies as a bare 500. POST a seed (the primary key, whose `KQ_`
   companion can only be minted at creation, plus the event-date field for Engagement objects), then widen with PATCH.
4. **This route derives no direct mappings.** On the minting path the platform infers plain column pairs from
   `sourceFields`; here it infers nothing. A body carrying only formula mappings is accepted with 200 and fails in the
   background as `CREATE_FAILED` about 30 minutes later. Write every direct pair as `sourceFieldLabel →
   targetFieldName` plus the formula pairs as `transformationFormula → targetFieldName` with
   `targetFieldReturntype`. `sourceFieldName` (the read spelling) is refused on input.
5. **Never name a platform-minted column**: `KQ_*`, `cdp_sys_*`, `DataSource`, `DataSourceObject`,
   `InternalOrganization`.

Why bother rather than letting the platform name it: the ordinary path re-mints the landing object with a fresh
per-org hash (asking for `..._AAAA1111__dll` produced `..._BBBB2222__dll`). The DLO name is what every mapping,
transform, identity ruleset and segment refers to. Pre-creating keeps it.

## 3. Changing a stream or its formula without disturbing downstream

Delete the stream only, keep its landing object, and re-adopt it:

```
DELETE /ssot/data-streams/<name>?shouldDeleteDataLakeObject=false
```

- `false` is required here: it preserves the DLO, its name, columns and every mapping, graph, segment and transform
  bound to it. `true` drops the DMO mapping and cascades.
- **Not for a mapped Salesforce CRM connector stream** (2026-10-21): there the keep-DLO delete left the stream in
  `ERROR` and the DLO unreadable, and broke policy-joined DMOs. Use the holder route instead (README "Conflicting
  guidance" point 11, `GOTCHAS.md` "Streams and connections").
- Deletion is asynchronous (`DELETING`). A create is refused while the connector event is still held (`EDTO '<event>'
  already in use`), and a delete can answer `404 ITEM_NOT_FOUND` yet still succeed. Wait; read back.
- The new stream gets a new platform-minted developer name; the DLO keeps the old stream's name, so the two disagree
  from then on. Find the real stream by asking which stream owns the DLO.

**Changing a primary-key formula re-keys the data.** Under UPSERT, re-keyed rows are inserted under the new key and
old-keyed rows linger until a full refresh. Plan a full stream refresh and expect churn in dependent graphs and
segments.

**A `DataSourceObject` metadata deploy does not change a live formula** (proven Sep 2026). Editing `<fieldFormula>`
and deploying returned `Succeeded`, component `Changed`, and two re-retrieves showed the old formula still live. The
formula lives in the runtime stream binding, which the Connect API create writes; an additive stream PATCH can
add a *new* formula to it (README, conflicting guidance 14), but cannot change an existing one.

The same delete-keep-DLO-and-adopt sequence repairs a column that a stream PATCH created **unbound** (see
`GOTCHAS.md`, Streams): the rebuilt stream binds every event column by name from a request that never names it.

## 4. Two blockers met while recreating, and the fixes

**A mapped field has downstream dependents.**
`DELETE data-model-object-mappings/<name>` → `CANNOT_DELETE_OBJECT_MAPPING_FIELDS_HAVE_DEPENDENCIES: Active__c`. The
DMO field was fed only by this stream and read by three data graphs. Fix (proven): give the field a second source
first. Create a small empty holder DLO, map one of its columns to the field (the mapping create also needs the holder's
primary key mapped to the DMO's `ssot__Id__c` or another key field), then the original mapping deletes (204). After the
real mapping is rebuilt, delete the holder mapping and DLO. The check is satisfied by any source feeding the field.

**A kit-managed stream will not delete through the Connect API.**
`DELETE data-streams/<name>` → `412 CANNOT_DELETE_ENTITY "Unable to delete the data stream definition."` with both
`shouldDeleteDataLakeObject` values; the DLO then refuses with `... is associated with a Data Stream`. The stream had
been created as a data kit component. Removing it from the kit in the UI clears kit membership but leaves orphan kit
metadata that still holds the association: `DataKitObjectTemplate:<dlo>`, `DataKitObjectDependency:<dlo>`,
`DataStreamTemplate:<stream>_<13 digits>`. Those had to be removed by a **human-reviewed destructive Metadata deploy**
(leave the `DataSourceObject` entries; they define the stream). Then the stream and DLO deleted with
`?shouldDeleteDataLakeObject=true` → 204 and the rebuild proceeded. This is the narrow exception recorded in the
README under "Conflicting guidance"; it is not part of an automated teardown. A stream that was never a kit component
has no such orphans and deletes directly.

Full order used: remove from kit (UI) → destructive delete of orphan kit metadata (human) → hold dependent DMO fields
with a holder source → delete stream and DLO → pre-create DLO under the same name → create stream adopting it with the
new formula → rebuild the DMO mapping → remove the holder → repopulate.

## 5. Per-org differences to resolve live

- The real stream name differs per org (re-minted hash). Find it from the DLO's owning stream, not from the source's
  name; a GET by the source name 404s.
- The Ingestion API connection can differ per org (different uuid tail). The recreate must point at the target's
  connection, and any formula literal that embeds the connection or `DataSourceObject` name must be rewritten for the
  target.
- Kit orphan metadata, if any, has per-org suffix variants.

## 6. Repopulating without waiting for the source system

Snapshot the raw source fields of every row before teardown (paged `LIMIT/OFFSET` via `query-sql`), then after the
recreate replay them through the Ingestion API. Batches of up to **1000 records** (about 100 KB) were accepted; 5000
(about 500 KB) returned `403` from the gateway. Ingestion latency differs per org: a record accepted with 202 took more
than ten minutes to appear in one preprod org.

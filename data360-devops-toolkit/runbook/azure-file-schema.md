# Azure Blob CSV: locate a missing field before editing the stream

Verified on three structured, headered file streams in a sandbox, 2026-12-24, Connect REST
v68.0. No stream edit, data refresh or backfill was performed. A configured data model object
(DMO) field alone is not evidence that the source supplies it.

## Read-only check

Run from this toolkit with the Salesforce CLI and Python 3. Use the original, case-sensitive
CSV names, not the DMO names with `__c`. Supply a trusted expected instance URL independently
of the CLI alias. Do not put credentials, file paths or signed URLs on the command line.

```sh
python3 -B scripts/azure_schema_preflight.py --org "$TARGET" \
  --instance-url "$EXPECTED_INSTANCE" --stream "$STREAM" \
  --require "$FIRST_COLUMN" --require "$SECOND_COLUMN"
python3 -B -m unittest discover -s scripts -p 'test_azure_schema_preflight.py'
```

The [checker](../scripts/azure_schema_preflight.py) compares names, not types, ordering,
record contents or access. It supports a single named CSV, not wildcard or headerless
feeds. Exit 0: required names present and discovered/selected names agree. Exit 1: missing
names or a difference between the file and the selection. Exit 2: unsafe, unsupported or
inconclusive input. Never treat a failed discovery as evidence of an empty source.

1. `GET /ssot/data-streams/{name}`. Check `connectorInfo.connectorType` is `AzureBlob`.
   Match `connectorInfo.connectorDetails.name` to a unique active `name` from
   `GET /ssot/connections?connectorType=AzureBlob`. Do not use `dataSource` for this join.
2. Use [Get connection fields](https://developer.salesforce.com/docs/data/connectapi/references/spec?meta=getConnectionFields):
   `POST /ssot/connections/{connectionId}/objects/files/fields`. This is schema discovery,
   not a write. Pass the file's `advancedAttributes` as a nested object. For the tested
   streams this included `importDirectory`, `fileName`, `delimiter`, `fileType`, `objectType`,
   `areHeadersIncludedInFile` and `isMissingFileFailure` as strings. Never log raw connection
   responses. Use a complete JSON body on stdin, not a second CLI process waiting on a slow
   upstream call. A truncated request is not a connector diagnosis.
3. Compare `fields[].name` from discovery, `sourceFields[].name` and
   `dataLakeObjectInfo.fields[].name` from the stream. The last list used unsuffixed names
   and included system fields. Compare required names, not raw counts.
4. Check [the actual mapping](dmo-mapping.md#4-read-mappings) separately, including key
   qualifiers, then verify runtime DMO fields and a scoped aggregate query. Do not infer
   runtime availability from the definition or ACTIVE status. Use only authorized records.

## Decision and rollout

- **Absent in discovery:** confirm file selection and parser settings, then request a
  complete revised source in an unwatched staging location. Do not map a constant, infer
  permissions from document names or substitute another feed's columns.
- **Discovered but not selected:** review [Add a Source Field](https://help.salesforce.com/s/articleView?id=data.c360_a_add_new_source_fields.htm&type=5)
  and [stream settings](https://help.salesforce.com/s/articleView?id=data.c360_a_data_stream_edit_settings.htm&type=5).
  Preserve all file settings. Test the connector-specific path on an isolated source first.
  Do not assume existing files are backfilled or a mix of old and new headers will work.
- **Selected but missing on the lake object:** inspect binding, compatible types, refresh
  history and [problem records](https://help.salesforce.com/s/articleView?id=data.c360_a_datastream_dlo_problem_record.htm&type=5).
  A column or a successful refresh alone does not prove that values arrived.
- **Bound but unmapped:** plan a pair-only merge, preserve every baseline pair and
  qualifier, and read back before testing. Review dependent indexes, processing and cost.
  A total-replace feed needs a full snapshot; a partial file may remove valid rows.
  An upsert needs explicit withdrawal handling. Verify withdrawals downstream.

## Conflicting guidance

On the tested files `refreshConfig.hasHeaders` was false while
`advancedAttributes.areHeadersIncludedInFile` was `"true"` and discovery returned the
expected names. Use the file-specific settings with discovery rather than assuming the
generic flag describes the file. An empty stream `mappings` list did not mean the
DLO-to-DMO map was empty. No evidence here establishes that a PATCH adding an ingested
column binds it on Azure; the [partial deployment](partial-deploy.md) warning about
unbound columns is a risk to check, not an Azure-specific reproduction.

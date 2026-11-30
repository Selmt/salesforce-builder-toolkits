# DMOs and DMO mappings over Connect REST

Creating and updating custom DMOs, creating a DLO→DMO mapping, reading mappings, adding, deleting and re-pointing
field pairs. Consolidated October 2026 from this toolkit's live tests (Aug 2026), a general migration skill, and
Connect API sessions run through a Data 360 MCP server (Jul 2026), checked against the spec. Adding a pair to an
existing mapping in place is proven in `field-fidelity-and-key-qualifiers.md` §2; this file is the overview.

## 1. Create a custom DMO

```
POST /services/data/v66.0/ssot/data-model-objects
{
  "name": "<Custom_Object>",
  "label": "<Custom Object>",
  "description": "...",
  "dataSpaceName": "default",
  "category": "PROFILE",
  "fields": [
    {"name": "<Key_Field>", "label": "<Key Field>", "dataType": "Text", "isPrimaryKey": true,  "isDynamicLookup": false},
    {"name": "<Other_Field>", "label": "<Other Field>", "dataType": "DateTime", "isPrimaryKey": false, "isDynamicLookup": false}
  ]
}
```

That is the spec's `post-DMO-input-example`. A body seen in MCP-session notes (`developerName`, `label`,
`sourceObject`) is not the spec's input shape; see README, conflict 10.

- The API name gains `__dlm`. The category set here is overwritten in practice by the first mapping (§3); create
  mappings in the source's creation order.
- No field may start with `KQ_` (`Data model fields cannot start with KQ_`).
- Standard `ssot__` DMOs are not created; only their custom fields and mappings travel (`pipeline-concepts.md` §11).

## 2. Update a DMO

`PATCH /ssot/data-model-objects/{dmo}` with the fields to change (label, description, new fields). A body built from a
GET must be filtered first. PATCH refuses (`Field 'creationType' is not writeable`):

- server-managed properties: `creationType`, `createdDate`, `lastModifiedDate`, `systemModstamp`, `id`, and other
  read-only properties the parser names (strip what it names, one per refusal, as for every write);
- every `KQ_*` field: those are derived by the platform (`field-fidelity-and-key-qualifiers.md` §3–4).

```python
READ_ONLY = {"creationType", "createdDate", "lastModifiedDate", "systemModstamp", "id"}

def dmo_patch_body(dmo):
    return {k: v for k, v in dmo.items() if k not in READ_ONLY and not k.startswith("KQ_")}
# apply the same KQ_ filter to the entries of dmo["fields"]
```

The spec declares `keyQualifierFieldName` on DMO and DLO field input; it is not implemented on any verb
(`field-fidelity-and-key-qualifiers.md` §3).

Relationships are not on the DMO record: `GET/POST /ssot/data-model-objects/{dmo}/relationships`. Body and
behaviour: `GOTCHAS.md` ("Write shape") and `field-fidelity-and-key-qualifiers.md` §4 and §6.

## 3. Create a mapping (one DLO onto one DMO)

```
POST /services/data/v66.0/ssot/data-model-object-mappings?dataspace=default
{
  "sourceEntityDeveloperName": "<Source>__dll",
  "targetEntityDeveloperName": "<Target>__dlm",
  "fieldMapping": [
    {"sourceFieldDeveloperName": "<Key>__c",   "targetFieldDeveloperName": "ssot__Id__c"},
    {"sourceFieldDeveloperName": "Email__c",   "targetFieldDeveloperName": "ssot__EmailAddress__c"}
  ]
}
```

Template: `templates/dmo-mapping-post.json`.

- **`fieldMapping` is singular on write**; reads return `fieldMappings`. The plural on a write is refused
  (`Unrecognized field` / `fieldMappings: unknown field`).
- A second POST for the same DLO→DMO pair answers `DUPLICATE_DLO_TO_DMO_MAPPING`; add pairs to the existing map
  instead (§5).
- The mapping answers `CREATING` and settles asynchronously. For readiness wait until the pair appears among the
  DMO's mappings, any status (`pipeline-concepts.md` §6).
- **Category compatibility** (`connect-api-catalog.md` §6): Engagement DLOs map only to Engagement DMOs; Profile and
  Other DLOs map to Profile or Other DMOs. The first mapping fixes a DMO's category, so replay in creation order.
- **Currency maps only to Currency** (proven 2026-10-29). A CRM currency field lands as a `Currency` DLO column; a
  custom DMO field created as `Number` is refused: `<col> 's type Currency is different from <field> 's type Number`.
  Create the DMO field as `Currency` (the platform then adds `cdp_sys_record_currency__c` to the DMO). A DMO field's
  type cannot be changed; an unmapped custom DMO can be deleted and recreated.
- **Field type compatibility** reported in the MCP-session notes: Text → Text or Picklist; Number → Number;
  Date → Date or DateTime; a lookup id → Text. Proven 2026-11-01 on CRM streams: **DateTime → Date is refused**
  (`ActivityDate__c 's type DateTime is different from ssot__ActivityDate__c 's type Date`; the CRM connector lands
  `Event.ActivityDate` and `EndDate` as DateTime), **Number → Text** and **Percent → Number** are accepted. An
  incompatible pair fails the whole POST and creates nothing; drop the pair or derive a compatible column in a
  transform.
- Map onto a transform's output DLO only after the transform is ACTIVE (`GOTCHAS.md`, "Asynchronous work").
- Never name `KQ_*` or `cdp_sys_*` columns; the platform adds `KQ_` → `KQ_` pairs itself
  (`field-fidelity-and-key-qualifiers.md` §4).

## 4. Read mappings

```
GET /ssot/data-model-object-mappings?dmoDeveloperName=<Target>__dlm&dataspace=default
GET /ssot/data-model-object-mappings?dloDeveloperName=<Source>__dll&dataspace=default     (spec)
```

Rows are under `objectSourceTargetMaps[]`; each carries its developer name (the `{map}` in the paths below) and its
`fieldMappings[]`. The DMO form is proven; other parameter spellings answered 400 in this toolkit's tests, which reads
like "no mappings". The migration notes used `sourceEntityDeveloperName=` as the filter; the spec does not declare it
(README, conflict 10). Confirm the DLO form in your org before relying on it.

A mapping for a DLO that is already gone reads as a dangling row and deletes with `ITEM_NOT_FOUND "DLO not found
..."`; count it as removed.

## 5. Add or update field pairs on an existing mapping

`PATCH /ssot/data-model-object-mappings/{map}/field-mappings/{fieldMap}`, which adds and merges. Body, proof and
the silent-drop and no-re-point traps: `field-fidelity-and-key-qualifiers.md` §2. Template:
`templates/dmo-field-mapping-patch.json`.

| Route | Verbs that answer |
|---|---|
| `.../data-model-object-mappings` | GET, POST |
| `.../{map}` | GET, DELETE, HEAD (no PATCH/PUT) |
| `.../{map}/field-mappings` | DELETE, PATCH (POST → `405 "Allowed are DELETE,PATCH"`). The spec's DELETE here takes no pair name |
| `.../{map}/field-mappings/{fieldMap}` | PATCH (proven). DELETE on this path is used in MCP-session notes but is not in the spec; see §6 |

A note from MCP-session work recommended `POST .../{map}/field-mappings` with a single-object `fieldMapping` and
`fieldName`/`targetFieldName` keys. That verb answers 405 here; use the PATCH above (README, conflict 10).

**Idempotency.** Re-adding a pair that exists was reported as `400 Field mapping already exists`. Read the map before
writing and treat that answer as "already there", not as a failure; `scripts/d360_rest.py` has `already_exists()` for
this.

## 6. Delete a field pair, or re-point it

```
DELETE /ssot/data-model-object-mappings/{map}/field-mappings/{fieldMap}
```

Field maps are named `<sourceField>_fieldmap_<targetField>`; read the name from the map rather than building it.
**Proven on a production org (2026-10-27):** the per-pair DELETE answered 204 and removed only that pair (25 pairs
before, 24 after, every other pair and the `KQ_` pairs intact, status still `ACTIVE`). The v66–67 spec declares DELETE
only on `.../{map}/field-mappings` with no pair name; do not use that path. Keep a pre-capture of the map and re-read
it afterwards anyway; if more than the one pair went, rebuild from the pre-capture with the PATCH in §5.

- Delete the `KQ_<field>` companion pair first, then the base pair; otherwise `412 MATCH_PRECONDITION_FAILED`.
- `CANNOT_DELETE_OBJECT_MAPPING_FIELDS_HAVE_DEPENDENCIES` or `500 INTERNAL_ERROR "<field>"`: a consumer reads a field
  only this pair feeds. Give the field a second source first (`computed-key-streams.md` §4).
- Re-pointing a mapped target field to another source column is delete and re-add, gated by everything that traverses
  the field: `partial-deploy.md` §7.
- The last mapping on a DMO will not delete; delete the DMO first (`teardown.md` §4).

## 7. Standard-mapping preview (unverified)

MCP-session notes describe `GET /ssot/data-model-object-mappings/{map}/standard-mappings` as a GET-only preview of the
standard field pairs the platform recommends (POST answered 405), useful to check required fields are mapped. The
path is not in the v66–67 spec and was not exercised here; treat a 404 as "not available in this org", not as an
error in the map.

## 8. Checklist for adding one field end to end

1. `GET /ssot/data-model-objects/{dmo}`: does the DMO field exist? If not, PATCH it in (§2).
2. Does the DLO column exist? If not, widen the stream or DLO (`partial-deploy.md` §4, `computed-key-streams.md`).
3. Pre-capture the map (§4), PATCH the pair (§5), re-read and compare pair by pair.
4. Run or refresh the stream so the column fills; check from a query
   (`python3 scripts/d360_rest.py <TAG> SQL "SELECT <field> FROM <dmo> LIMIT 5"`).

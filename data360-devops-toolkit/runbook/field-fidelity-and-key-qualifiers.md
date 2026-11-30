# Field fidelity, mapping drift, and key qualifiers

After a move, the target can look right and still be narrower than the source: landing objects missing columns,
mappings missing pairs, `KQ_` columns absent. Established August 2026 by a field-by-field census of a source and a QA
target, then confirmed on preprod and production.

## 1. Missing columns and pairs: sort them before fixing anything

A census of 85 shared landing objects found most objects "one column short" of the source. Sorted, the differences
fell into four classes with different causes and different fixes:

| Class | Example | Cause | Fix |
|---|---|---|---|
| Platform bookkeeping column | `cdp_sys_record_currency__c` missing on every DLO the REST engine created | The engine correctly leaves `cdp_sys_*` and `KQ_*` out of DLO create bodies (naming them collides and the create dies as a bare 500). The platform re-adds most of that class by itself but not this one column. Nothing reads it | **Do nothing.** The column is reserved; nothing is starved |
| Missing `KQ_` companion column | `KQ_BrandCode__c` | The designation was not made in the target, or the DMO-side column has no live relationship holding it | §3 and §4 below |
| Business column the source system lacks | Eight custom CRM fields on an Account stream | The fields exist on the CRM org behind the source and not on the CRM org behind the target. A stream can only select what its source declares | Out of scope for Data 360: a Salesforce metadata deployment in the CRM org, then widen the stream |
| Business column hand-added in the source | A formula column added on a web-analytics landing object; an extra id column added by hand | Added through the UI in the source; no API route reproduces it automatically | Repeat the hand step, or decide it is not needed (check whether any mapping reads it) |

Also check the connection schema itself: one web-analytics connection in the target declared 13 fewer source fields
than the source's (`<module>.accountId` in 13 modules), so the gap started at the connection, not the formula on top.
`PUT /ssot/connections/{id}/schema` is an upsert and can widen it; existing streams then need a rebuild to pick it up.

The consequence test that matters: list **target DMO fields fed by nothing**. In the census that was 8 fields, and
those were the only real release items; every other difference was harmless or out of scope.

Report anything unreadable as "unreadable / not compared", never as absent.

## 2. Adding a missing pair to an existing mapping (proven Aug 2026)

The claim "no endpoint adds a field pair to an existing mapping; it must be deleted and rebuilt" is wrong. Routes:

| Route | Verbs | Behaviour |
|---|---|---|
| `/ssot/data-model-object-mappings` | GET, POST | POST creates a whole map; `DUPLICATE_DLO_TO_DMO_MAPPING` if one exists |
| `.../{map}` | GET, DELETE, HEAD | No PATCH/PUT (`405 "Allowed are DELETE,GET,HEAD"`) |
| `.../{map}/field-mappings` | DELETE, PATCH | POST → `405 "Allowed are DELETE,PATCH"` |
| `.../{map}/field-mappings/{fieldMap}` | PATCH | Spec summary says "Delete…"; the description says "Add or update field mappings". It **adds and merges** |

The proving call: 48 field mappings before, 49 after, the one new pair present, every prior pair and all six
platform-minted `KQ_` pairs intact, status still ACTIVE.

```
PATCH /services/data/v66.0/ssot/data-model-object-mappings/<MAP_DEVELOPER_NAME>/field-mappings/<SourceField>_fieldmap_<TargetField>

{"sourceEntityDeveloperName": "<Source_DLO>__dll",
 "targetEntityDeveloperName": "<Target_DMO>__dlm",
 "fieldMapping": [{"sourceFieldDeveloperName": "<SourceField>__c",
                   "targetFieldDeveloperName": "<TargetField>__c"}]}
```

Template: `templates/dmo-field-mapping-patch.json`.

- The write key is `fieldMapping` (singular); a GET returns `fieldMappings` (plural).
- Field maps are addressed by their own developer name, `<sourceField>_fieldmap_<targetField>`.
- Read mappings with `GET /ssot/data-model-object-mappings?dmoDeveloperName=<dmo>`; other parameter spellings answer
  400, which reads like "no mappings".
- **Send the complete pair set, not one pair**, unless you hold a pre-capture to rebuild from. Merge semantics are
  established for the calls made, not guaranteed for every future one; under replace semantics a one-pair body would
  destroy the rest.
- A pair whose target is a `KQ_` column that does not exist on the DMO is **dropped with HTTP 200**, no warning.
  Compare a pre-capture with a fresh GET pair by pair after every write.
- PATCH cannot **change** the source of an already-mapped target field (200, silent no-op). Re-pointing is delete and
  re-add; see `partial-deploy.md` §7.
- A fix made by hand in one org does not reach the next. If no pipeline step produces it, it stays an operator step in
  the production plan, written as "the field is absent there", not "check whether it is mapped".

## 3. Key qualifiers: two different things

| Thing | What it is | API |
|---|---|---|
| **Designation** on a DLO field | Marks a landing object's field as key-qualified; the platform then materialises `KQ_<field>__c` beside it | **None.** Data Cloud Setup UI only |
| **Named assignment** | Assigns an org-level qualifier name (one per source system) to that field, which is what puts values into the `KQ_` column | **None.** Setup → Key Qualifiers UI only |
| `KQ_<field>__c` column on a **DMO** | Derived state, inherited through mappings from whichever DLO fed each row | Not settable; exists while a live relationship holds it (§4) |

Every route was tried (Aug 2026) and refused:

| Asked | Answer |
|---|---|
| `GET ssot/key-qualifiers`, `GET data-lake-objects/{dll}/key-qualifiers` | 404 `NOT_FOUND` |
| `GET metadata?entityType=KeyQualifier` | 400 `INTERNAL_ERROR` |
| SOQL or Tooling on `MktDatalakeSrcKeyQualifier` | sObject type not supported |
| `keyQualifierFieldName` on `POST/PATCH data-lake-objects`, `PATCH data-model-objects`, `PATCH data-streams` | 400 `JSON_PARSER_ERROR: Unrecognized field`. The spec declares this property on `DataObjectFieldInputRepresentation`; it is not implemented on any verb |
| `keyQualifierName`, `usageTag`; `null`/`""` to clear | same refusal; there is no clear route either |
| A field named `KQ_...` on a DMO or DLO | `Data model fields cannot start with KQ_` / `Data Lake fields cannot start with KQ_` |

Still true in October 2026: there is no Connect API for key qualifiers. Two platform changes landed in September 2026
that may narrow the gap, neither yet tested with this toolkit:

- Key qualifier definition syntax was added to file-based data kits (core PR 139928).
- Source fields can now be key qualifiers (core PR 128488).

UI limits reported in the same period:

- Auto-generated key qualifier fields cannot be removed in the UI. Treat a
  designation as one-way, like the relationship-created `KQ_` columns in §4.
- Adding a key qualifier throws internal errors in some orgs. Budget time
  for a support case in the key qualifier step of the run.

Consequences:

- Recreating an object cannot restore a designation.
- A data kit carries `MktDatalakeSrcKeyQualifier` (the qualifier **names**), not the assignments. The mandatory
  `KQ_*` file strip before a kit deploy removes the derived columns, not assignments. The new file-based kit syntax
  above may change what a kit can carry; re-test before relying on it.
- The only way found to compare two orgs: screenshot the Key Qualifiers Setup page in each and diff the text. One pair
  of orgs differed by 61 assignments.
- A transform's `outputDataObjects[].fields[].keyQualifierField` is a naming echo, not a designation (declared on 37
  of 37 fields of an object with 4 designated).
- The label is a **second act**. Designating makes the `KQ_` column exist; without the named assignment it serves null.
  Measured: every row of a 13-million-row Account DMO in a target had `KQ_Id__c` null, against a four-way split by
  source system in the source.
- Assign by **source system**, not by object: one object's `Account ID` field belonged to the CRM qualifier while a
  normalised external id on the same object belonged to the warehouse qualifier.
- Designate the **base field**; the `KQ_` column cannot be created directly.

## 4. When the `KQ_` column exists on a DMO

Measured: the DMO's `KQ_<field>__c` column exists while **at least one live relationship of creation type `Custom` or
`Standard` joins on the base field**, whether the base field is standard or custom. It vanishes when the last such
relationship goes:

```
POST relationship  <Child>__dlm.<Key>__c -> ssot__Account__dlm.<External_Id>__c
  -> within ~20-40 s the DMO gains KQ_<External_Id>__c; SELECT on it returns 200
DELETE that relationship -> 204
  -> immediately gone; SELECT back to 400 INVALID_ARGUMENT: unknown column
```

A relationship the platform minted for a calculated insight did not appear to hold a column up in the target (it did in
the source), so that half of the rule is not settled.

The platform drops an `ssot__` prefix when naming the companion: `ssot__PartyId__c` is qualified by `KQ_PartyId__c`.
Read the base field's `keyQualifierName` for the authoritative spelling.

Asymmetry: posting a DMO-to-DMO relationship writes a **permanent** `KQ_` column on the data lake side (no removal
route), while the DMO-side column reverts within seconds of the last relationship going. A relationship POST is not a
reversible probe. A field that is a key qualifier's base cannot be deleted afterwards, so only relate
fields you intend to keep.

Creating a relationship also makes the platform add a `KQ_<source column>` → `KQ_<field>` pair to every mapping
feeding that field (Oct 2026), and once both ends exist the platform back-fills `KQ_ → KQ_` pairs into mappings that
are already in place, with no write from anyone (Aug 2026).

## 5. Where missing key qualifiers bite, and the deploy sequence

A mapping posted before its designations is **not** spoiled; the `KQ_` pairs arrive later by themselves. What fails is
everything that **reads** a `KQ_` column:

```
CI         HTTP 400 ENTITY_SAVE_ERROR, Cannot find type for node <dmo>.KQ_<field>__c
Graph      HTTP 400 INVALID_API_INPUT, Field not found for the field api name: KQ_<field>__c
Transform  refused naming <dll>.KQ_<field>__c
IdRes      The data model object 'ssot__PartyIdentification__dlm' can't be used for identity resolution.
```

Deploy sequence that works:

1. Build connections, streams, DLOs, transforms, DMOs; **stop before the mapping tier** (if a transform reads an
   undesignated column, stop before transforms too).
2. Generate a worklist of designations the target lacks, grouped by DLO so each object is opened once in Setup
   (`templates/key-qualifier-worklist.md`). Work only rows that are actionable now; rows whose object does not exist
   yet come back on the next worklist.
3. A person makes designations and named assignments in Data Cloud Setup.
4. Continue the run. Regenerate the worklist after each pass; never work from a stale copy.

When an error names a `KQ_` column, check in order:

1. Is the base field designated on the **DLO** that feeds it? (The error names the DMO column; the designation is on
   the DLO field underneath.)
2. Does the **DMO** carry the column? It needs a live Custom or Standard relationship on the base field. A mapping
   cannot create it.

**The circular case.** A CI selects `ssot__Account__dlm.KQ_<Ext_Id>__c`, and in the source that CI's own minted
relationship is what holds the column. In the target the CI cannot be created while the column is absent. Break the
circle with a **transient** relationship (`POST /ssot/data-model-objects/{dmo}/relationships`, Custom) that mints the
column in under a minute; create the CI; then release the transient relationship **only while at least one
`CalculatedInsight` relationship remains** on the base field, and re-read afterwards. If the column disappears, the CI
and graphs behind it fail immediately: re-post the hold and escalate. Do not leave the hold in production as
undocumented drift.

An identity resolution ruleset refused because `KQ_PartyId__c` vanished (its relationship was deleted during a
teardown) is recovered the same way. Also confirm the DMO has a mapping whose feeding stream is not in ERROR.

## 6. Relationships on a non-key target field (Oct 2026)

A relationship whose target is not the target DMO's primary key (child sales lines joined on an external account
number to a custom field on Account) is created and goes CREATING → ACTIVE in about 60 s, like a key-based one. Body:
exactly `sourceObjectName, sourceFieldName, targetObjectName, targetFieldName, cardinality, relationshipOwner:
"DataCloud"`. Side effect: key qualifiers designated on both endpoint fields.

Not followed by: real-time data graphs (need the parent primary key in the join), related-list enrichments (need the
Individual or Unified Individual primary key), and segments when the join field has empty values. If one of those
matters, stamp the parent's id onto the child with a batch transform and relate on the key. Check uniqueness and
coverage of the target field first.

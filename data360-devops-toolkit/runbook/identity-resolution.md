# Identity resolution rulesets: create, filter, run, verify, use, delete

Learned 14–17 November 2026 building a global Individual ruleset for CRM Leads and Contacts in a sandbox (1.19 M
source rows, filtered to one country), through the hosted Data 360 MCP (`d360_ir_*`) and Connect REST v66.0–67.0.
Older ruleset facts (naming, `rulesetId`, delete by id) are in `GOTCHAS.md` "Data graphs, CIs, segments".

Helper: `scripts/ir_tool.py` (sf CLI session, read-only) prints one line per ruleset, waits for a run, counts
links per source, and builds the full update body. Use it instead of reading the ruleset JSON by hand.

## 1. Before you create

- One Individual ruleset per data space is normal. Omit `rulesetId` for it, so the outputs are the standard
  `UnifiedIndividual__dlm` / `IndividualIdentityLink__dlm` (`GOTCHAS.md`). Propose label and id to the customer first.
- Map every source to Individual **and** the contact point DMOs (Email, Phone, Address) with the record Id as the
  contact point Id and as `PartyId`. A contact point keyed by anything else (for example Email as `ssot__Id__c`)
  gives duplicate Ids for every blank value. Check: `COUNT(*)` against `COUNT(DISTINCT ssot__Id__c)` per DMO.
- Look for data space member filters on the source DLOs (`GET /ssot/data-spaces/default/members`). Identity
  resolution only sees the rows the data space lets through; a filter there is not the same as a ruleset filter and
  does not lower billing.

## 2. Match rules the platform accepts (2026-11-14)

Validation on save, observed in the UI and the API:

| Rule | Verdict |
|---|---|
| Postal code with `ExactNormalized` or fuzzy | Refused: postal code accepts only `Exact` |
| Name + street + postal code | Refused as too weak; adding city and country made it valid |
| Name + external account id (for example an ERP customer number), even with city | Refused as too weak |
| Fuzzy first name + exact last name + exact normalised email / E.164 phone | Accepted |

Design from the data, not from the defaults: shared emails and phones (clinic switchboards, `info@`, placeholder
values such as `test@test.com`) merge colleagues and relatives when the rule lacks the full name. Count the pairs per
key with SQL on the DMOs before publishing. Blank placeholders and strip titles (`Dr.`, `Prof.`) in a transform or
formula; fuzzy matching tolerates case, not junk prefixes.

## 3. Filters

The filter is an **allowlist** on the primary DMO only: only rows that match are processed and billed. Engineering
confirmed it in;
the UI caption was corrected in October 2026. Up to 3 groups (OR) of up to 3 conditions (AND); no "is blank".

Write shape (MCP `d360_ir_update` / `d360_ir_create`):

```json
"filters": {"filters": [{"entityName": "ssot__Individual__dlm",
  "filterCriteria": {"filterCriteria": [{"filterDefinitions": {"filterDefinitions": [{
    "fieldName": "ssot__ResidenceCountryId__c", "filterOperator": "EQUALS", "value": "PT",
    "caseSensitiveFilter": false, "shouldTrim": true}]}}]}}]}
```

- **Write the value without quotes** (2026-11-16). `IN` with `'PT'` (saved that way through the UI) and `EQUALS` with
  `'PT'` both published and ran `SUCCESS` with **0 unified profiles** while 9,651 rows held `PT`; `EQUALS` with `PT`
  unified all 9,651. A quoted value worked in an earlier test on a different field (see "Conflicting guidance").
- Two `EQUALS` on the same field are refused as a duplicate entry; use `IN` (value list format untested without
  quotes) or one group per value.
- **Read filters at API v67.0 or later.** At v66.0 `GET /ssot/identity-resolutions[/{id}]` returns no `filters`
  property, so the ruleset looks unfiltered. An update body built from a v66 read drops the filter, and the next run
  processes every row (2026-11-17).
- Changing a filter on a ruleset triggers a full reprocess. After a filter change the Profile Engine team offered a
  courtesy run at zero cost if asked ; use it when a test run would be large.

## 4. Updating a ruleset

`d360_ir_update` refuses partial bodies: `Include input for the 'label' field`, then `Include match rules in the
ruleset '${ruleLabel}'`. Send label, `doesRunAutomatically`, every match rule, every reconciliation rule and the
filter. `scripts/ir_tool.py body <org> <ruleset> --filter FIELD OP VALUE` prints that body from the live ruleset
(MCP shape `{rules: [{criteria: {criteria: [...]}}]}`). The update returns `PUBLISHING`; wait for `PUBLISHED`
(about a minute) before a run.

## 5. Run and verify

1. `d360_ir_run` needs `{"identityResolution": "<1ir id>", "input": {}}`.
2. Poll the ruleset, not the tables: `ir_tool.py wait <org> <ruleset> --after <submit time>`. A filtered run on
   about 10 k rows took about 10–15 minutes.
3. `sourceProfiles` always shows every row of the primary DMO, filtered or not. Trust `matchedSourceProfiles`
   and `totalUnifiedProfiles`.
4. `SUCCESS` with `totalUnifiedProfiles: 0` means the filter kept nothing: check the value format (section 3).
5. Count links per source with SQL. **Change the query text between polls**: `query-sql` served a cached result
   for an identical statement (`resultComputedAt` older than the run). `ir_tool.py links` adds a timestamped alias.

## 6. Using the result in Apex (duplicate check, related records)

`IndividualIdentityLink__dlm` holds `SourceRecordId__c` (the Salesforce Id for CRM connector sources) and
`UnifiedRecordId__c`. Two SOQL queries find every record unified with a given Lead or Contact:

```apex
List<IndividualIdentityLink__dlm> own = [SELECT UnifiedRecordId__c FROM IndividualIdentityLink__dlm
    WHERE SourceRecordId__c = :String.valueOf(recordId) WITH SYSTEM_MODE LIMIT 1];
// then: SELECT SourceRecordId__c FROM IndividualIdentityLink__dlm WHERE UnifiedRecordId__c = :own[0].UnifiedRecordId__c
```

- Split the ids by prefix (`003` Contact, `00Q` Lead) and load the records `WITH USER_MODE`, so users only see what
  CRM sharing allows.
- `__dlm` rows cannot be inserted in tests: keep the two queries behind a `@TestVisible` static that returns
  mocked source ids in `Test.isRunningTest()`.
- Records created after the last run have no link yet; keep an exact-match SOQL fallback (email, or name and city).
- A match percentage is not in the link table. Score each pair in Apex (unique key email or phone → very high;
  full name + street, postal code or company → high; and so on) and show the agreeing keys.

## 7. Deleting a ruleset

Besides segment membership DMOs (`GOTCHAS.md`), **Data 360 enrichments on CRM objects** hold the Unified DMOs. The
delete answers only the DMO name, for example `UnifiedssotIndividualXyz__dlm` (2026-11-16). Related list and copy
field enrichments live in `DataObjectLookup` / `FieldEnrichmentDefinition`, which are not queryable through SOQL
or the Tooling API; segments, data graphs, CIs and data actions listed empty. Delete the enrichments in Setup,
Object Manager, `<Contact|Lead|Account>`, Data 360 Related List / Copy Field (and any page entries), then delete
the ruleset once by id and poll.

## 8. Data space and mapping fixes met on the way (2026-11-16)

- Remove a member filter: `PUT /ssot/data-spaces/default/members` with
  `{"members": {"members": [{"memberName": "X__dll", "filter": {}}]}}`. An empty `conditions` array is refused as
  JSON, an empty `conditions` object as "Filter without conditions".
- The primary-key pair of a mapping cannot be deleted (`Cannot delete mapping of primary key field`), and changing
  its source is refused in sandboxes (`Switch Mapping is not supported on Sandbox Org`). Re-key by recreating the
  map: put holder pairs on another source's map for every field a consumer reads, delete the map, recreate it, then
  remove the holders (`GOTCHAS.md` "Deletes").
- Adding field pairs to the same DMO in parallel failed with `Error binding fields`; add them one after another.
- A mapping delete may answer `UNKNOWN_EXCEPTION` and still remove the map; read the map back.

## 9. Combined match keys as party identification rows (2026-12-29)

Proven in a sandbox with about 1.2 M accounts from three CRMs: every group predicted offline came out of the run, plus one correct extra
(the platform trims a hidden space that the query kept). The full run took about 14 minutes.

Use it when plain criteria are refused as too weak (section 2) or when names, addresses and numbers need cleaning first.

1. A DCSQL batch transform reads the source lake tables and writes one row per record and filled key, for example ERP number + postal code,
   name + street + postal code, name + street + city, name + phone + postal code. Columns: unique Id (`<record id>_<source>_<key type>`), party id,
   type, name, number. Write no row when any part of the key is empty.
2. Map the output to `ssot__PartyIdentification__dlm`.
3. One rule per key with a single criterion: `ssot__IdentificationNumber__c`, `Exact`, `partyIdentificationInfo` with `partyName` = `ssot__Name__c`
   and `partyType` = `ssot__PartyIdentificationTypeId__c`. The platform accepts it as the only criterion of a rule.
4. Predict before the billed run: rows that share a key belong together, chain them (union-find), and compare the groups after the run.

- **Matching ignores case** (`caseSensitiveMatch: false`). 15-character Salesforce ids differ only by case, so unrelated records collide
  (one org: about 300 k ids, 200 k distinct in lower case). Use the 18-character id.
- Every party identification row needs its own Id; rows that share Id, data source and data source object are reduced to one.
- Rerun the batch transform before each matching run; it does not follow the source by itself unless scheduled.
- `lastJobCompleted` already changes when a run **starts**. Wait until `lastJobStatus` leaves `IN_PROGRESS`.
- Changing match rules, or mapping a new table to a DMO the ruleset uses, makes the next run a full one.

## Conflicting guidance

- **Quoted filter values.** A test (2026-10-14) shows
  `"value": "'profiles_persistidos.csv'"` (quotes inside the value) on `DataSourceObjectId__c`, and that run
  unified 100 profiles. On 2026-11-16 the same quoting kept zero rows on `ssot__ResidenceCountryId__c`, saved both
  through the UI and the API, while the unquoted value worked. **Recommended:** unquoted. If you must use quotes,
  check `totalUnifiedProfiles` after the run and switch if it is 0.

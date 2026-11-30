# The Data 360 CRM connector permission set, and creating CRM streams

What decides which CRM objects and fields Data 360 can ingest, the three ways to open them up, the
platform behaviours that make the permission set tricky to change safely, and how to create the CRM
data streams by API once access is in place. Findings come from a pharma org (August 2026), a
manufacturing org (May 2026) and a medtech sales org (October 2026), Checked against field reports on
17 October 2026.

## What the permission set is

| Property | Value |
|---|---|
| Label | `Data Cloud Salesforce Connector` |
| API name | `sfdc_a360_sfcrm_data_extract` |
| Full name with namespace (Metadata API) | `sfdcInternalInt__sfdc_a360_sfcrm_data_extract` |
| Type | Session-based (`hasActivationRequired = true`) |
| Licence | `Cloud Integration User` |
| Description | "Allows object and field access for ingestion to Data Cloud." |
| Old API name (before Winter '25) | `sfdc_c360a_sfdctrust_permSet`. Scripts that still use it return 0 rows. |

The permission set is created automatically when the CRM org is connected to Data 360 and is assigned
to the hidden integration user that the Salesforce CRM connector runs as. It is the single gate for
**Data Streams → New → Salesforce CRM**: an object or field it cannot read does not appear in the
wizard, and it is also missing from the connection's own field list in the Connect API
(`POST /ssot/connections/{id}/objects/{object}/fields`).

**Symptom that leads here:** a custom object, or a custom field on a standard object, is missing from
the data stream picker, or a stream body is refused because a field is unknown.

In SOQL use the name without the namespace (`Parent.Name = 'sfdc_a360_sfcrm_data_extract'`). In
`package.xml` and file names use the namespaced full name.

## What has to be granted

- **Objects** need both `Read` and `View All Records`. With only `Read`, Data 360 does not list the
  object. Never grant Create, Edit, Delete or Modify All.
- **Fields** need `Read`. There are three levers, and choosing between them is a governance decision:

| Lever | Scope | New fields covered automatically? |
|---|---|---|
| Per-field read (`fieldPermissions`) | One field | No; repeat for every new field |
| `viewAllFields` on an object | Every field of that object | Yes |
| `View All Field (Global)` system permission (Spring '25) | Every field of every object | Yes |

- **Event, Task and User** have no object permission row to grant through Apex DML: activity access
  comes from the `ActivitiesAccess` / `ViewAllActivities` system permissions the connector permission
  set already carries. Grant their **fields** only (`templates/apex/3_activity_user_fields_read.apex`).
- **History objects** (for example `OpportunityFieldHistory`) cannot be granted through
  `objectPermissions`; validation fails with "no CustomObject named OpportunityFieldHistory found".
  History visibility follows the parent object.
- **Compound sub-fields** (`BillingPostalCode`, `FirstName`, `Geolocation__Latitude__s`,
  `FiscalYear`…) cannot be referenced in `fieldPermissions`. Grant the compound parent
  (`BillingAddress`, `Name`, `Geolocation__c`) and drop the sub-fields. `EntityParticle` reports them as
  `IsPermissionable = true`, so filter them out with an sObject describe before building the file.
- **Setup and picklist-like objects** (RecordType, OpportunityStage, UserRole, Group…) follow their
  parent; granting them object read is harmless but adds no fields.

## Three ways to apply a grant

| Method | What it does | Use it for |
|---|---|---|
| **Scoped Metadata delta** | Deploy a small permission set file listing only the objects (Read + View All Records) and the individual field reads you approved, for example Tier 1 (core sales objects) and Tier 2 (buffer objects). `ViewAllData` stays off. | Production and any governed or multi-org setup. Reviewable, repeatable, least privilege. |
| **Metadata delta with `viewAllFields`** | Same file shape, but each object gets `viewAllFields = true` instead of field rows. | Orgs that accept every field of the listed objects, now and in future, and want no field maintenance. |
| **Apex DML broad grant** | Anonymous Apex inserts `ObjectPermissions` (Read + View All Records) for every queryable object, then `FieldPermissions` (Read) for every permissionable field. | Sandboxes and proofs of concept where the goal is to open the connector quickly. |

**Default (2026-11-08, user decision): open the connector fully** — Read + View All Records + View All Fields on
every grantable object — unless the customer explicitly asks for a scoped grant. Do it at the start of a project,
before creating streams. A scoped grant leaves every other field invisible to **Add Source Fields** and to the
connection's field list, so each later report needs another grant round (production org, 2026-11-08: a 17-field
grant had to be widened the same day). See "Conflicting guidance" 1 for the older production recommendation.

**Production refuses the Metadata route** (2026-11-08): a deploy, even `--dry-run`, of
`sfdcInternalInt__sfdc_a360_sfcrm_data_extract` failed with `You can't make changes to an integration permission
set.` Use the Apex DML scripts below; they work in production.

### Full grant in four runs (any org)

```bash
sf apex run -o <org> -f templates/apex/1_objects_read_viewall.apex   # twice: children need their parent first
sf apex run -o <org> -f templates/apex/1_objects_read_viewall.apex
for i in 1 2 3 4 5 6; do sf apex run -o <org> -f templates/apex/5_view_all_fields.apex; done   # until "pending 0"
sf apex run -o <org> -f templates/apex/3_activity_user_fields_read.apex                       # Event, Task, User
```

`5_view_all_fields.apex` sets `ObjectPermissions.PermissionsViewAllFields = true` in batches of 150, which replaces
the per-field loop (`2_fields_read.apex.tmpl`) for every object that accepts it. Production org result
(2026-11-08): 566 objects with Read + View All Records, View All Fields on 562, 4,983 field rows materialised, the
connection's Account field list grew from 208 to 401 and Opportunity from 49 to 123. `ContractLineItem`,
`Entitlement`, `EntitlementContact` and `ServiceContract` refuse View All Fields
(`LicenselessIntegrationPermConstrainer does not allow type=permission`); add them to the list in
`3_activity_user_fields_read.apex` to grant their fields one by one. Snapshot `ObjectPermissions` and
`FieldPermissions` with the SOQL below first.

### Scoped or `viewAllFields` Metadata delta

1. **Snapshot first, twice**, because the retrieved file is not a faithful picture of the org (see
   behaviour 2 below):

   ```bash
   sf project retrieve start -m "PermissionSet:sfdcInternalInt__sfdc_a360_sfcrm_data_extract" \
     -o <org> --target-metadata-dir /tmp/connector-backup --unzip

   sf data query -o <org> -r csv -q "SELECT SobjectType, PermissionsRead, PermissionsViewAllRecords, PermissionsViewAllFields FROM ObjectPermissions WHERE Parent.Name = 'sfdc_a360_sfcrm_data_extract' ORDER BY SobjectType" > objects_before.csv
   sf data query -o <org> -r csv -q "SELECT Field, PermissionsRead FROM FieldPermissions WHERE Parent.Name = 'sfdc_a360_sfcrm_data_extract' ORDER BY Field" > fields_before.csv
   sf data query -o <org> -q "SELECT PermissionsViewAllData, PermissionsViewAllFields FROM PermissionSet WHERE Name = 'sfdc_a360_sfcrm_data_extract'"
   ```

   Use `--target-metadata-dir`, not `--output-dir`, so the retrieve cannot dirty a `force-app/` tree.
2. **Build only the delta** from `templates/connector-delta/`. To copy access from a reference org,
   run the same two queries there and diff the CSVs. Never copy a reference org's whole file: any
   object that exists there but not in the target fails the entire deploy, and a wholesale copy widens
   access beyond what was reviewed.
3. **Mind the system permissions.** If the file contains `<userPermissions>` at all, list every system
   permission the org currently has (see behaviour 3). The safest delta has no `userPermissions` block.
4. **Validate, then deploy** with API version 66.0 or later:

   ```bash
   sf project deploy start --metadata-dir templates/connector-delta -o <org> --dry-run
   sf project deploy start --metadata-dir templates/connector-delta -o <org>
   ```

   A validate of a large file on this managed-namespace permission set can sit `InProgress` for 25
   minutes or more after all components passed. Run it with `--async` and poll with
   `sf project deploy report -i <id>`.
5. **Verify with SOQL** (queries below), then in Data 360 refresh the connector and confirm the object
   and field appear in **New Data Stream → Salesforce CRM**. That is the real proof.

### Apex DML broad grant (sandbox / POC)

Scripts in `templates/apex/`. They look up the permission set by name, so no record id is hardcoded.
Run as an admin; the `sfdcInternalInt` namespace does not block DML on its permission rows.

```bash
sf apex run -o <org> -f templates/apex/1_objects_read_viewall.apex   # run it twice: child objects need their parent first
for off in $(seq 0 40 1600); do
  sed "s/__OFF__/$off/" templates/apex/2_fields_read.apex.tmpl > /tmp/f.apex && sf apex run -o <org> -f /tmp/f.apex
done                                                                  # 40 objects per run keeps each transaction under limits
sf apex run -o <org> -f templates/apex/3_activity_user_fields_read.apex  # Event, Task, User: fields only
sf apex run -o <org> -f templates/apex/4_check.apex                    # per-object read / view-all / missing fields
```

Errors such as "bad value for restricted picklist field" on insert are objects that are not
permissionable; the scripts count and skip them. In a retail production org (October 2026)
all 814 insert candidates failed this way because every grantable object was already open, so a
run that inserts 0 can mean "nothing left to grant". Check the `@@ UPD` lines too: updates to existing
rows can fail on their own (see Conflicting guidance 2).

Enabling Data 360 grows this permission set by itself. In the retail org, object grants went
from 500 to 784 and `viewAllFields` objects to 764 while provisioning ran (21 October 2026). Audit after
provisioning has finished, not during it. Stop the field loop once the offset passes the number
of granted objects (the debug line prints it).

## Four behaviours to know before touching it

These were verified by real deploys in a pharma org (August 2026) and reverted afterwards.

1. **Object and field deploys are additive.** Entries missing from the file are left untouched. A full
   file deploy left 541 Case and 293 Account field grants intact although the file did not list them.
   So a tiny delta file is safe and cannot strip access by omission.
2. **Retrieve is lossy.** For every object with `viewAllFields = true`, the retrieved XML omits that
   object's `fieldPermissions` entirely, and it also omitted 45 objects the org had. In one org the file
   held 244 field entries while SOQL counted 3,178. Audit with SOQL on `ObjectPermissions` and
   `FieldPermissions`, never with the file.
3. **System permissions (`userPermissions`) are replaced, not merged.** A deploy that lists some system
   permissions switches off the ones it does not list. `ViewAllData` can be enabled in the org yet
   missing from the retrieved file, so a file built from a retrieve can silently drop it. If you keep it,
   also list its dependencies; otherwise the deploy fails with
   "Permission ViewAllData depends on permission(s): ViewDataLeakageEvents, ViewEventLogFiles, ViewPlatformEvents".
4. **Revoking needs an explicit `false`.** Omitting an entry removes nothing. Deploy
   `<readable>false</readable>` for each field, and `viewAllFields` false plus `readable` false for the
   fields it auto-granted. Unticking View All Fields in Setup does not restore the previous per-field
   state; the Metadata route does.

More limits:

- **CPQ objects can't be granted.** Granting `SBQQ__Quote__c` (and other CPQ managed objects) fails
  with `user license Cloud Integration User doesn't allow the permission` (2026-10-16).
- **Some retrieve tools report success and write nothing.** A Copado retrieve of
  `sfdcInternalInt__sfdc_a360_sfcrm_data_extract` reported success but wrote no file
  (`isRetrieved: false`) (2026-10-07).
  Check the file exists, and audit with SOQL either way.
- **A "permission" error can be a transient schema lookup.** A Pricebook2 error that looked like
  missing permission was really an intermittent 404 on the schema lookup (2026-10-11). If the
  grant is visible in `ObjectPermissions`, retry before changing the permission set.
- `View All Field (Global)` cannot be switched on through this permission set's metadata. The deploy is
  rejected because the global permission depends on "View All Fields" for objects outside the permission
  set (`AnalyticsDatakitDeployEvent`, `ContextAgent`, `DataGuidance`…). Per-object `viewAllFields`
  gives the same field access for the listed objects; enable the global switch in Setup if it is wanted.
- Enabling `viewAllFields` on an object materialises one `FieldPermissions` row per field, which is
  why field counts jump after such a deploy.

## SOQL audit queries

```sql
-- object grants
SELECT SobjectType, PermissionsRead, PermissionsViewAllRecords, PermissionsViewAllFields
FROM ObjectPermissions WHERE Parent.Name = 'sfdc_a360_sfcrm_data_extract' ORDER BY SobjectType

-- field grants for one object
SELECT Field, PermissionsRead FROM FieldPermissions
WHERE Parent.Name = 'sfdc_a360_sfcrm_data_extract' AND SobjectType = '<Object>'

-- totals
SELECT COUNT(Id) FROM ObjectPermissions WHERE Parent.Name = 'sfdc_a360_sfcrm_data_extract'
SELECT COUNT(Id) FROM FieldPermissions WHERE Parent.Name = 'sfdc_a360_sfcrm_data_extract'

-- system permissions that must stay off in a governed org
SELECT PermissionsViewAllData, PermissionsViewAllUsers, PermissionsViewAllFields
FROM PermissionSet WHERE Name = 'sfdc_a360_sfcrm_data_extract'
```

## The Setup UI alternative

For a handful of objects: **Setup → Permission Sets → Data Cloud Salesforce Connector → Object
Settings →** object → **Edit** → `Read` + `View All Records`, tick `Read Access` on the fields (or
`View All Fields`) → **Save**. Use Metadata when the change spans many objects, needs review, or must be
reproduced across orgs.

## Creating CRM data streams by API

`templates/scripts/create_crm_streams.py` creates Salesforce CRM streams over
`POST /ssot/data-streams` with Data 360's default naming and the right category (medtech sales org,
October 2026). Rules it encodes:

- **Fields come from the connection, not from the CRM describe.** Read them with
  `POST /ssot/connections/{connectionId}/objects/{object}/fields`. The connection reports types the
  way the stream expects them (for example `IsDeleted` as Text) and only lists fields the connector
  permission set can read. A body built from the describe is refused with
  "sourceField X does not match the data type in source system".
- **Landing field names:** the CRM API name with every `__` collapsed to `_` (`Account__c` →
  `Account_c`). Past 40 characters, drop the trailing `_c`; if still past 40 and the field is namespaced,
  drop the namespace too, then cut to 40 (`SVMXC__SM_Optimizer_Message_Creation_Date_Time__c` →
  `SM_Optimizer_Message_Creation_Date_Time`). A landing name Data 360 does not expect is refused as
  "data lake fields are missing a value: <name>" (pharma org sandbox, 2026-10-29).
- **Formula columns** (the data kit's `ActivityType`, `EndDateOnly` and similar) go into `mappings[]` of the
  create body as `{transformationFormula, targetFieldName, targetFieldReturntype}`, with a matching entry in
  `dataLakeFieldInputRepresentations`. Proven on a CRM stream (pharma org sandbox, 2026-10-30). The ID-prefix
  formula the data kit ships (`IF(LEFT(sourceField['RelationId'],3)=="001","Account", … ,)` with an empty final
  else) returns null on every row; end the chain with an explicit value such as `"Other"`.
- **Do not send** `DataSource`, `DataSourceObject`, `KQ_*` or `cdp_sys_*` fields (the platform adds
  them), nor the GET-only keys `connectorDetails.type`, `columnMappingProperties` and file settings such
  as `hasHeaders`; they are refused.
- **Naming:** Data 360 names UI-created CRM streams `<Object>_<15-character CRM org id>`, with `__c`
  removed and the object part cut to 24 characters. Using the same convention keeps API-created and
  UI-created streams consistent. Some older orgs use a `<Object>_str` suffix instead; follow what the
  org already has.
- **Category:** chosen on the stream by what the data is; the DMO takes its category from the first DLO
  mapped to it (it reads `UNASSIGNED` until then), never the other way round. Profile for Lead, Contact,
  Account and CampaignMember; Engagement for event-like objects (Case, Event, Task, Order) with
  `CreatedDate` as the event time (immutable, always filled); Other for reference data (RecordType,
  DatedConversionRate, Campaign, Asset, Contract). Never choose to save cost. If the target DMO already
  shows a category, another DLO is mapped to it: list its mappings and make sure your category is
  compatible (see Conflicting guidance 3).
- **Refresh:** `refreshMode: UPSERT` with `fullRefreshIntervalDays: DAYS_10`. Upsert alone never
  removes deleted CRM rows, which matters for territory and assignment objects (see
  `../data360-governance-toolkit/GOTCHAS.md`).
- **Authenticate with an External Client App using the client credentials flow**, and fetch a new
  token on every run. An access token copied from `sf org display` goes stale between sessions and
  produced intermittent 401s.
- **Skip redundant streams.** `AccountContactRelation` in one org had about 1.2M rows, about 89% of them
  the direct relation that `Contact.AccountId` already holds, with empty roles; nothing used it, so the
  stream was dropped. Stream only what the agent, semantic model or governance needs.
- **Adding an ingested field to an existing CRM stream is UI-only** (October 2026): Data Streams → stream →
  Add Source Fields, then add the field to the DMO mapping. A field created after the stream will not
  appear on its own. Rechecked 2026-11-08: the hosted MCP's `d360_datastream_update_sfdc` only patches
  filters, refresh interval, formula fields and the label. The dialog lists only fields the connector
  permission set can read, so grant first. Scripting the dialog in Safari (AppleScript + JavaScript through the
  shadow DOM) worked once, then Lightning in Safari showed "Sorry to interrupt: CSS Error" on every record page
  and hid the header actions (Refresh Now, Add Source Fields) even in a fresh session; use Chrome for this step. **A formula column can be added over REST** with an additive
  `PATCH /ssot/data-streams/{name}` and body `{"mappings": [{transformationFormula, targetFieldName,
  targetFieldReturntype}]}`: it bound and filled every row, unchanged rows included, after the next run on seven
  CRM streams (pharma org sandboxes, 2026-10-30). The next run can take about an hour to start.
- **A data kit reinstall** added the kit's formula columns and mapping pairs to existing kit streams and left
  pairs added over REST in place (pharma org sandbox, 2026-10-30). Mappings on kit-managed streams can be
  changed over REST (add and per-pair delete), so the kit is not needed to maintain them.
- Start a first run after creation with `POST /ssot/data-streams/{name}/actions/run`.

## Conflicting guidance

### 1. Which grant method

| Source | Method |
|---|---|
| Medtech sales sandbox, October 2026 | Apex DML broad grant: Read + View All Records on every queryable object (run twice so parents exist before children), then field reads in batches of 40 objects, then Event/Task/User fields. |
| Pharma org, August 2026 | Additive Metadata deploy with `viewAllFields = true` per object plus Read and View All Records; system permissions listed in full because they are replaced. |
| Manufacturing org, May 2026 | Scoped Metadata delta with per-field reads for an approved Tier 1 / Tier 2 object list; compound sub-fields and history objects dropped; `ViewAllData`, `ViewAllUsers`, `ViewAllProfiles` explicitly off. |

| Production org, 2026-11-08 (user decision) | Full Apex grant: Read + View All Records on every grantable object, then View All Fields by `5_view_all_fields.apex`. The Metadata route was refused in production (`You can't make changes to an integration permission set`). |

**Recommendation (2026-11-08):** open the connector fully with the Apex scripts (section "Full grant in four
runs") unless the customer asks for a scoped grant. It works in production, where the Metadata route is refused.
Use the **scoped Metadata delta** only when a customer requires reviewed, least-privilege access, and where the org
accepts metadata deploys to the permission set.

**Superseded recommendation (before 2026-11-08):** "use the scoped Metadata delta for production and any governed
or multi-org setup ... Use the Apex broad grant only in sandboxes and proofs of concept." It still applies when the
customer's governance demands least privilege; it fails outright in orgs that refuse metadata changes to
integration permission sets.

### 2. Product2 and Pricebook2

| Source | Finding |
|---|---|
| Medtech sales sandbox, October 2026 | The Apex grant failed for `Product2`, `Pricebook2`, `Idea` and `PushTopic`, attributed to the Cloud Integration User licence; `OpportunityLineItem`, `Product2` and `Pricebook2` could not be streamed. |
| Manufacturing org, May 2026 | The scoped Metadata file included `Product2` (121 fields), `Pricebook2` and `PricebookEntry`, and validation reported no component error for them. |
| Older field reports (2024 and 2025) | Read on `Product2` and `Pricebook2` was granted on the connector permission set (2024-10-29; 2025-04-01). |
| 2026-10-11 | A Pricebook2 "permission" error turned out to be an intermittent schema lookup 404. |
| retail production org, 21 October 2026 | `Read` on `Product2`, `Pricebook2`, `PushTopic` and `Idea` was already present; setting `View All Records` failed with `c2c.integrationconstraints.LicenselessIntegrationPermConstrainer does not allow type=permission, label= View All Product2` (same for the other three). The connection still listed the fields (`POST /ssot/connections/{id}/objects/Product2/fields` returned 31, `Pricebook2` 15). |

**Recommendation:** split the question in two. **`Read`** on Product2 and Pricebook2 can be granted
(older field reports, the manufacturing and retail orgs). **`View All Records`** on them is
refused by the Cloud Integration User licence constraint (retail org, October 2026; the
medtech failure is probably the same constraint). Product2 and Pricebook2 have no record-level
sharing, so `Read` already exposes every record and is enough for the connector to list them. Before
promising either object in a design, check the connection's field list for it rather than
`PermissionsViewAllRecords`, and confirm it appears in the stream wizard.

### 3. CampaignMember category (added 2026-10-29)

| Source | Finding |
|---|---|
| Earlier text in this file (October 2026) | "Engagement for event-like objects (Case, Event, Task, CampaignMember, Order)". |
| Manufacturing Flex Credits sandbox, 2026-10-29 | The architect chose Profile for CampaignMember and Account by data meaning, not cost. `ssot__CampaignMember__dlm` read `PROFILE` there, but only because a Marketing Cloud Next kit had mapped its Profile `CampaignMember_Home` stream to it 25 minutes earlier. A first draft of this entry claimed the DMO was Profile "before anything was mapped to it"; that was wrong and is withdrawn. |

**Recommendation:** stream CampaignMember as **Profile** (it is a membership of a person in a campaign, which
segments and identity resolution work on) and map it to `ssot__CampaignMember__dlm`
(`LeadOrContactId` → `ssot__IndividualId__c`, as the Marketing Cloud kit does). The category comes from your DLO;
the DMO inherits it from the first mapping.

### 4. Adding columns to an existing CRM stream (added 2026-11-01)

| Source | Finding |
|---|---|
| This file, October 2026 | "Adding a field to an existing CRM stream is UI-only." |
| Pharma org sandboxes, 2026-10-30 | A formula column added by `PATCH /ssot/data-streams/{name}` bound and filled on seven CRM streams. |

**Recommendation:** ingested source fields still need the UI (Add Source Fields). Formula columns can be added
over REST by additive PATCH; changing an existing formula is refused, so add a new column under a new name instead.

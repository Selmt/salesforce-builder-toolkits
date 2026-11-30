# B2B Analytics for Marketers: data kit prerequisites without the Sales data kit

B2B Analytics for Marketers (B2BAM, internal name "B2BMA") is the Tableau Next dashboard set for pipeline, ABM and
attribution in MC Next. Its setup page lists "deploy the Sales data kit", "deploy the Events data kit" and "enable
Opportunity Influence". In an org that already ingests CRM Account, Contact, Lead and so on through its own streams,
**do not deploy the Sales data kit**: map the required fields yourself. Proven on three orgs of one customer
(dev, pre-production, production), 2026-11-01.

## 1. What the install actually checks

The install chain (`create-chain.json`, task `B2BAnalyticsReadinessTask`) evaluates seven flags.

| Flag | Fail message | What it reads |
|---|---|---|
| `B2BAnalyticsEnabled` | "B2B Analytics must be enabled before installation." | access check; customers can't flip it (license/permission) |
| `CdpProvisioned` | "Data Cloud must be provisioned …" | Data 360 provisioning |
| `TableauPlatformActivated` | "Tableau platform must be activated …" | org preference |
| `SalesDataKitDeployed` | "Sales Data Kit must be deployed and all required DMO fields must be mapped …" | cached marketing config `B2BAM_SALES_KIT_STATUS` |
| `EventsDataKitDeployed` | "Events Data Kit must be deployed and all required DMO fields must be mapped …" | cached marketing config `B2BAM_EVENT_KIT_STATUS` |
| `AttributionOnUmaEnabled` | "Attribution must be enabled …" | access check |
| `OpportunityInfluenceEnabled` | "Opportunity Influence must be enabled …" | marketing config, set on the Opportunity Influence setup page |

The two "data kit" flags **do not check that a kit was deployed**. They are a cached boolean that the setup page sets
from `validate-dmo-fields` (§2). Product team confirmation: "We don't actually check if the sales data kit is installed;
if a customer has its own mappings, as long as they satisfy the specific mappings we need, it should be enough".
The install also needs the semantic model on Modeling v8+ with status Completed
(`GET /services/data/v67.0/marketing-intelligence/default/modeling`).

## 2. The required fields and the check

`POST /services/data/v67.0/marketing-intelligence/default/modeling/validate-dmo-fields`, body
`{"dmoFields": {"<Dmo>__dlm": ["<Field>__c", ...]}}`, answers `{"allFieldsMapped": true|false}`. Read-only.

**Send names without the `ssot__` prefix.** The platform adds it. Prefixed names (`ssot__Account__dlm`,
`ssot__Id__c`) always answer `false`, also in an org where everything is mapped (2026-11-01: an org answered `false`
with prefixes and `true` without). Send the two sets as two calls.

Sales data kit set:

```json
{"dmoFields": {
  "Account__dlm": ["Id__c", "Name__c", "AccountTypeId__c"],
  "AccountContact__dlm": ["Id__c", "AccountId__c", "IndividualId__c"],
  "Opportunity__dlm": ["Id__c", "Name__c", "CloseDate__c", "CreatedDate__c", "CustomerAccountId__c", "IsClosed__c",
                       "IsWon__c", "LeadSourceId__c", "OpportunityStageId__c", "OwnerUserId__c", "Probability__c",
                       "TotalAmount__c"],
  "User__dlm": ["Id__c", "FullName__c"]}}
```

Events data kit set:

```json
{"dmoFields": {"CalendarEvent__dlm": ["Id__c", "ActivityDateTime__c", "StartDateTime__c", "EndDateTime__c",
  "CalendarEventSubtype__c", "DurationMinutesQuantity__c", "Name__c", "OwnerId__c", "RelatedAccountId__c"]}}
```

The field lists are hard-coded client-side and not discoverable from the API.

**Placeholder lakes don't count.** Marketing Performance Intelligence maps `MarketingIntelligenceProfile__dll`,
`MarketingIntelligenceEngagement__dll`, `MarketingIntelligenceOther__dll` (and `MarketingIntel*2__dll`) onto these DMOs.
A field mapped only from a placeholder counts as unmapped. A DMO "with mappings" in the UI can therefore still fail.
List the real sources with `GET /ssot/data-model-object-mappings?dataspace=default&dmoDeveloperName=ssot__<Dmo>__dlm`
and ignore the `MarketingIntelligence*` rows. The placeholder mappings can stay; a real source next to them is enough.

The page caches the result. After mapping, open the B2B Analytics setup page again so it re-runs the check.

## 3. Building the missing pieces

Typical gap in an org with its own CRM streams: Opportunity, User and Event are not streamed at all. Create one CRM
stream each and map it; no kit.

| CRM object | Stream category | Event date | DMO | Why |
|---|---|---|---|---|
| Opportunity | **Other** | none | `ssot__Opportunity__dlm` | A deal record updated in place, not an event; the Sales Cloud bundle streams it as Other, and the MI placeholder already makes the DMO Other (an Engagement lake is refused) |
| User | **Profile** | none | `ssot__User__dlm` | Sales Cloud bundle category; DMO is Profile through its placeholder |
| Event | **Engagement** | `CreatedDate` | `ssot__CalendarEvent__dlm` | An activity at a point in time; `ActivityDateTime` moves on reschedule, so it is not the event date. DMO is Engagement through its placeholder |
| OpportunityContactRole (optional) | Other | none | `ssot__OpportunityContactRole__dlm` | Opportunity Influence attributes by contact role; not part of the field check |

Check each DMO's category before creating streams (it is fixed by its first mapping, usually the placeholder). If a DMO
already shows another category, stop.

Mapping pairs that work (landing field → DMO field, `ssot__` omitted):

- **Opportunity** (the Sales data kit's own mapping, minus `KQ_` pairs): Id→Id, Name→Name and →OpportunityName,
  AccountId→CustomerAccountId, Amount→TotalAmount, CloseDate→CloseDate, CreatedDate→CreatedDate, IsClosed→IsClosed,
  IsWon→IsWon, LeadSource→LeadSourceId, StageName→OpportunityStageId, OwnerId→OwnerUserId, Probability→Probability
  (Percent→Number accepted), Type→OpportunityTypeId, CampaignId, ContractId, Description, ExpectedRevenue→
  ExpectedRevenueAmount, ForecastCategory(Name), IsPrivate, LastActivityDate, LastModifiedDate, LastStageChangeDate,
  NextStep, TotalOpportunityQuantity→TotalProductQuantity, DataSource→DataSourceId, DataSourceObject→DataSourceObjectId.
- **User**: Id→Id, Name→FullName, FirstName, LastName, Username, Email, Phone→PhoneId, Title, Department, CompanyName,
  Country→CountryCode, IsActive, UserType, ManagerId, UserRoleId→RoleId and →UserGroupId, AccountId, ContactId,
  ForecastEnabled, FullPhotoUrl, SmallPhotoUrl, DataSource, DataSourceObject.
- **Event**: Id→Id, Subject→Name, ActivityDateTime, StartDateTime, EndDateTime, EventSubtype→CalendarEventSubtype,
  DurationInMinutes→DurationMinutesQuantity (Number→Text accepted), OwnerId→OwnerId, AccountId→RelatedAccountId,
  WhatId→RelatedItemId, CreatedDate, LastModifiedDate, ShowAs→CalendarShowAs, IsAllDayEvent, IsChild, IsGroupEvent,
  IsReminderSet, ReminderDateTime, RecurrenceInstance, RecurrenceTimeZoneSidKey→RecurrenceTimeZone,
  RecurrenceType→RecurringEventFrequencyUOM, DataSource, DataSourceObject. **Not** ActivityDate or EndDate: the CRM
  connector lands them as DateTime and the DMO fields are Date; DateTime→Date is refused with
  `ActivityDate__c 's type DateTime is different from ssot__ActivityDate__c 's type Date`.

Stream and mapping bodies: `../data360-devops-toolkit/runbook/connect-api-catalog.md` §8 and `dmo-mapping.md` §3.
Run each new stream once (`POST /ssot/data-streams/{name}/actions/run`).

## 3a. Install still fails on the Sales data kit although `validate-dmo-fields` is true (2026-11-03)

Seen in a pre-production org: Events passed, Sales failed, the page's own check (`MIModelingValidateDMOFieldsController`)
answered `allFieldsMapped: true` for both sets. Platform logs show why:

- the readiness task logs `Deploy Sales Data Kit status (buId=<BU>): null`: the value was never stored;
- every page load calls `B2BMASetupPageWrapperController.upsertMarketingConfiguration` with
  `{businessUnitId: <BU>, configName: IsSalesDataKitMapped, configValue: true}` and the UI logs `dmo_validation_error`
  (`uxerr`, `eventSource: Sales Data Kit`);
- the server error (`MarketingConfigurationServiceImpl.upsertMarketingConfiguration`, "Couldn't upsert org
  value"): `MarketingConfigurationUpsertException: Failed to create marketing configuration: duplicate value found:
  ConfigurationType duplicates value on record with id: 1R6…`.

The upsert looks for the record under the business unit, doesn't find it, tries a create, and collides with an existing
`MarketingConfiguration` row of the same type (likely written without that BU, for example by an earlier Sales data kit
attempt). `MarketingConfiguration` is not queryable (SOQL/Tooling `INVALID_TYPE`, REST `NOT_FOUND`), so the row can't be
fixed from the org: raise it with the B2BAM owners or a support case, quoting the `1R6` id and the BU id.

## 4. Why not the Sales data kit

- Since Winter '27 the Sales data kit is optional in MC Next setup
  ([release note](https://help.salesforce.com/s/articleView?id=release-notes.rn_mktg_sales_data_kit.htm&release=264&type=5&language=en_US);
  rollout targeted complete by 21 Oct 2026).
  Some existing orgs need the "optional sales data kit" gate added by provisioning.
- The kit maps Account, Contact, Lead, Opportunity and User onto the standard DMOs. Where those already have streams it
  fails or adds a second set of mappings, and kit components are locked: removing them needs Support to unlock the kit
  (internal KA "Marketing Cloud Next Data Kit Unlock Scenarios"). The bulk unlock tool silently missed components and
  support spent 8+ hours unlocking by hand in Oct 2026.
- The setup page marks the Sales data kit step done only after Deploy or
  `connect/uma-provisioning/data-kits/optional`.
  B2BAM itself does not read that step; it reads the field check in §2.

## 5. Owners

Raise B2BAM, MC Next setup and data kit deployment problems in a Salesforce support case.

## Conflicting guidance

- **Recommended (2026-11-01):** map the required fields from your own CRM streams; validate with unprefixed names.
- **Superseded:** "the Sales data kit, Events data kit and Opportunity Influence must be deployed/enabled" as read on
  the setup page. The kits are a shortcut to the mappings, not a requirement. Opportunity Influence still has to be
  enabled.
- **Superseded:** reading `allFieldsMapped: false` from a call with `ssot__`-prefixed names as "not mapped".

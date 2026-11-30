# 10 — Migrating consent into MC Next (MCE / CRM → MC Next)

Learned on a retail production org migrating from MCE (Oct–Nov 2026, release 264, API 68.0). Sources: Help
[005316463](https://help.salesforce.com/s/articleView?id=005316463&type=1) (supported and unsupported writes),
[Create Consent flow element](https://help.salesforce.com/s/articleView?id=platform.flow_ref_elements_mktg_consent_request.htm&type=5),
the consent product team in a support case (26–29 Oct 2026), and tests in the org.

## 1. Model in one paragraph

MC Next consent is keyed on **contact point value** (email, E.164 phone) + **Communication Subscription Channel Type**
id. **No record means opted out**. It is checked at send time through the
subscription on the send action. CRM objects `CommSubscription` (`0Xl`), `EngagementChannelType` (`0eF`) and
`CommSubscriptionChannelType` (`0eB`) hold the definitions; CRM `CommSubscriptionConsent` rows are a separate store
that MC Next does not read. The store sends obey depends on the tenant (checked 2026-11-17): **HSDB**
(`MessagingSubscriptionConsent`, no cache) for tenants set up on 264+ after the HSDB gate, **Data 360 DLOs plus a cache**
(90 days) for older tenants. Both sync to the **Communication
Subscription Consent** DMO with an audit trail, which is why only supported writes through the consent service count.

> Conflicting guidance: until 2026-11-17 this runbook said consent lives *in* the DMO. That holds only for pre-HSDB
> tenants; on HSDB tenants the DMO is a synced copy. 

## 2. Decide the source of truth first (ask the customer)

CRM orgs that ran MCE often have **two** consent models:

| Object | Typical use | Example volume |
|---|---|---|
| `ContactPointTypeConsent` (legacy) | general consent log per channel and brand (`<Brand>-Marketing-Email`), what MCE syncs from | full history, ~27M rows per brand |
| `CommSubscriptionConsent` (new) | written by an identity/preference platform since go-live of the new model | changes only, tens of thousands |

They disagree for a share of people (15% of the overlap in one org) and neither is always newer, so don't merge by
"latest wins" without asking. One customer's answer (Nov 2026): `ContactPointTypeConsent` is authoritative for
**channel** consent, `CommSubscriptionConsent` stores **preferences**; an unsubscribe made in Marketing Cloud that is
newer than the CRM record wins and is written back to CRM. Ask:

1. Which object decides "may we send on this channel"?
2. Which systems write consent today (find them: `GROUP BY CreatedBy.Name`)?
3. Should MC Next unsubscribes be written back to CRM during the MCE parallel run?

## 3. Analyse before loading (read only)

Stream the CRM consent object into Data 360 **unmapped** (staging) and query it. Templates:

```sql
-- volume per consent name and status
SELECT Name__c, PrivacyConsentStatus__c, COUNT(*) FROM <CPTC_STAGING>__dll GROUP BY 1, 2;

-- per email address: opt-ins, conflicts, shared addresses, placeholders
WITH e AS (
  SELECT k.Name__c AS consent, LOWER(TRIM(c.Email__c)) AS email,
         MAX(CASE WHEN k.PrivacyConsentStatus__c = 'OptIn' THEN 1 ELSE 0 END) AS anyin,
         MIN(CASE WHEN k.PrivacyConsentStatus__c = 'OptIn' THEN 1 ELSE 0 END) AS allin,
         COUNT(DISTINCT c.Id__c) AS contacts
  FROM <CPTC_STAGING>__dll k JOIN <CONTACT_STREAM>__dll c ON c.IndividualId__c = k.PartyId__c
  WHERE c.Email__c IS NOT NULL GROUP BY 1, 2)
SELECT consent, COUNT(*) emails, SUM(anyin) optin,
       SUM(CASE WHEN anyin = 1 AND allin = 0 THEN 1 ELSE 0 END) conflicts,
       SUM(CASE WHEN contacts > 1 THEN 1 ELSE 0 END) shared,
       SUM(CASE WHEN anyin = 1 AND email LIKE '%<PLACEHOLDER_DOMAIN>' THEN 1 ELSE 0 END) optin_placeholder
FROM e GROUP BY 1;
```

- CRM consent `PartyId` is the CRM **Individual** (`0PK`, `Contact.IndividualId`), not the Contact id.
- **Placeholder addresses** can be a large share of opt-ins (2.4M of 10.3M in one brand). Find the domain the old
  journeys exclude and filter it out.
- Only **opt-ins** need loading on day one; opt-outs add nothing when no record already means opted out.
- The consent date: `CaptureDate` is often empty; use `EffectiveFrom`. The importer ignores rows older than an
  existing consent date.
- Check the addresses exist as contact points (`ssot__ContactPointEmail__dlm`); an import only updates existing ones.

## 4. Initial backfill: pick the path by volume

| Path | Throughput / limit | Status (Nov 2026) |
|---|---|---|
| **Consent import, CSV** (Consent tab) | 50,000 rows per file, ~2 min per file; one file per channel × subscription × status; two columns: contact point value, consent date | Supported, recommended for one-time loads. A file with a bad row can stay "Processing" forever: clean it first |
| **Consent import, Bulk API 2.0** `{"operation":"consentImport"}` (no `object`) | no 50K limit | Returns `FEATURENOTENABLED … HSDB provisioning is required (org perm ConsentOnHsdbProvisioned)` unless provisioned. The consent product team can enable it ahead of GA per customer |
| **Data Cloud-Triggered Flow + Create Consent** on a staging DMO | batches of 200, **~50–100K per day** | Supported, too slow for millions (1M ≈ 2 weeks). Use for ongoing changes, not the backfill |
| **Global consent Connect API** `/globalconsent/consentstatus/write` (listed in Headless 360) | — | Exists, but not a supported MC Next write path; don't use for send consent |
| Direct load into the consent DMO | — | Honoured but skips the audit log, costs credits, cache can drift; not recommended |

Recommended: CSV or Bulk API consent import for the history, flow with Create Consent for changes from then on.

## 5. Ongoing sync: record-triggered flow with `createConsent`

Since release 264 (GA 12 Oct 2026) the action works in record-triggered flows. Template:
`templates/consent_sync_record_triggered.flow`. Rules found by deploying it:

- Action: `<actionName>createConsent</actionName>` / `<actionType>createConsent</actionType>`, one input
  `consentRequest` whose `apexValue` is JSON: `{"recordList":[{"engagementChannelTypeId","commSubscriptionId",
  "commSubscriptionChannelTypeId","contactPointValue","consentStatus":"OptIn|OptOut","senderCode":"",
  "flowName","assetName","flowTriggerType":"RecordAfterSave","flowDataSpaceApiName":""}]}`. Merge fields such as
  `{!Get_Contact.Email}` work inside the string. It is not in `/actions/standard`.
- Run it on an **AsyncAfterCommit** scheduled path. An async path needs an **IsChanged** condition (or "only when
  updated to meet criteria"); `AND(<filter>, OR(ISNEW(), ISCHANGED({!$Record.PrivacyConsentStatus})))` as
  `filterFormula` satisfies it. Without it activation fails: "For a path that runs asynchronously, configure the flow
  to run only when a record is updated to meet the condition requirements or select the Is Changed operator".
- On `ContactPointTypeConsent`: Get Records Contact where `IndividualId = {!$Record.PartyId}`, skip empty and
  placeholder emails, branch on `PrivacyConsentStatus`.
- Once MC Next unsubscribes are written back to CRM, skip the write-back user to avoid a re-trigger loop.
- Before activating, list the org's other flows on the consent object: some revert the status or flag accounts for
  sync on update.

## 6. Gotcha: subscriptions created in CRM before MC Next

**Symptom:** activating a flow with `createConsent` fails with `ACTIONCALL_INPUT_VALIDATION_FAILED`
("Hmm, something's not right"), on any object and even with a literal email address. Deploying as Draft succeeds;
`sf project deploy` shows only the generic text, Tooling `PATCH FlowDefinition {"Metadata":{"activeVersionNumber":N}}`
shows the element and error code.

**Cause (Nov 2026):** the communication subscriptions and channel types were created directly in CRM before MC Next
setup. MC Next setup creates its **own** Email/SMS `EngagementChannelType` and a default "Marketing" subscription;
the same action with those ids activates. Check with
`SELECT Id, Name, CreatedBy.Name, CreatedDate FROM CommSubscription` and the same on `EngagementChannelType`: two
"Email" channel types is the tell.

**Fix (confirmed 2026-11-03, consent product team in a support case + test):** the dependency is on MC Next's
**Engagement Channel Type**, not on the subscription. Keep the existing subscription and add one
`CommSubscriptionChannelType` on it that points at MC Next's Email channel type:

```
POST /services/data/v68.0/sobjects/CommSubscriptionChannelType
{"Name":"<Sub>Email_MCN","CommunicationSubscriptionId":"<EXISTING_0Xl>","EngagementChannelTypeId":"<MCN_EMAIL_0eF>"}
```

The flow then activates with `<EXISTING_0Xl>` / `<NEW_0eB>` / `<MCN_EMAIL_0eF>`, and an end-to-end test wrote
`OPT_IN` to `ssot__CommunicationSubscriptionConsent__dlm` within the same second; the CRM `CommSubscriptionConsent`
rows (written by the customer's preference platform on the old channel types) were not touched. Use the new channel
type id on send actions. Don't create a second subscription with the same meaning.

## 7. Safety and testing

- A consent import or Create Consent sends nothing by itself. Check active flows that could react: query
  `FlowDefinitionView WHERE IsActive = true AND TriggerType IN ('Segment','Activation','DataCloudDataChange',
  'FormSubmissionEvent','AutomationEvent')`, retrieve unmanaged active flows and grep for `sendEmailMessage`,
  `emailAlert`, `emailSimple`.
- Import one file first, then check: consent count in the DMO rose by the file's rows, the CRM consent objects didn't
  change, no new rows in `ssot__EmailEngagement__dlm`.
- Test a flow with a copy scoped to one record (`Id` filter + an IsChanged filter on a harmless empty field) and
  deactivate right after. In zsh, split Tooling query results with a script, not `set -- $VAR` (zsh doesn't
  word-split). A destructive deploy of a flow that was once active can fail; delete it in Setup → Flows.

## Conflicting guidance

- **Recommended (2026-11-02):** initial history by **consent import** (CSV, or Bulk API `consentImport` once the org
  perm is provisioned); **Create Consent in a flow for ongoing changes** (record-triggered on the CRM consent object
  since 264, or Data Cloud-triggered).
- **Superseded (2026-10-31, `AGENT_INSTRUCTIONS.md`):** "stage rows with a Batch Data Transform, then a Data
  Cloud-Triggered Flow calls Create Consent; small POCs: CSV import" as the migration path. Still valid for ongoing
  changes coming from Data 360, but at ~100K/day it is not a backfill path for millions of rows.
- **Superseded (Help 005316463 as of Nov 2026):** "Create Consent is only available in Data Cloud-Triggered,
  Automation Event-Triggered and On-Demand flows". The 264 release note and the consent product team confirm record-triggered
  flows; the help article lags.

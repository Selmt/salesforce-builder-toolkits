# 01 — Audience grain and activation

## The decision

| Requirement | Segment on | Activate on | Rows / emails | Contact point | Logged recipient id |
|---|---|---|---|---|---|
| One email per person | Unified Individual | Unified Individual | 1 per person | 1 per person | source Individual |
| One email per account (one chosen contact) | Unified Account | Unified Account | 1 per account | lowest CPE id (or `filterLimit` order) | Unified Account Id |
| One email per account × person | Unified Account | Unified Individual | 1 per account × person (same key repeated) | 1 per person | source Individual |
| One email per account × person, exact per-account email and keys | custom DMO (account × person) | same custom DMO | 1 per row | the row's own email path | the DMO primary key |
| One email per Account Contact | Unified Account | Account Contact | 1 per Account Contact incl. duplicates | 1 per Account Contact | Account Contact Id |

Rules of thumb:
- **The activated object decides everything downstream**: row key, contact point, recipient id in engagement, click token.
- The activation-triggered Flow start object must be the **segment root** (gap A4).
- Account fields used in segment criteria are reliable through Segment API even where Segment Builder hides them.

## Custom account × person DMO (when exact per-account keys are needed)

Batch data transform → Profile DMO with primary key `<UnifiedAccountId>|<UnifiedIndividualId>`:
- inner join Account Contact to the Unified Link Account and Unified Link Individual on **id + key qualifier**;
- left join the Contact Point Email of the chosen Account Contact's own Individual (id + key qualifier);
- pick one row per key with a text sort key (`HasEmail|LastModified|ids…`), `MAX` per key, join back;
- OVERWRITE output; fill the `KQ_*` columns after the relationships exist (otherwise sends fail with
  "Message was missing a recipient email address").
- Relate it N:1 to Unified Account, Unified Individual, Account, Individual, Contact Point Email.

## Activation bodies

See `templates/activation_ua_to_ui.json` (segment on Unified Account, activate on Unified Individual) and
`templates/activation_ua_to_ua_email_order.json` (Unified Account activation with the contact point chosen by
email ordering). Contact-point paths are one `{"queryPaths":{"queryPath":[from,to]}}` per hop.

Inspect what an activation produced:

```sql
SELECT "Id__c","Segmented_Entity_Id__c","Activated_Entity_Id__c","Activation_Record__c","Activation_Publish_Timestamp__c"
FROM "AAL_DataCloud_<targetId>__dlm" WHERE "Activation_Id__c" = '<15-char activation id>'
```

`Activation_Record__c` holds the JSON the Flow receives (attribute preferred names, `EmailAddress`, `Segmented_Entity_Id__c`).

## Segment API notes
- `segmentType: UI` needs `segmentCreationFlow: "Datakit"` on create and update.
- Update body accepts only `displayName`, `description`, `includeCriteria`, `segmentType`, `segmentCreationFlow`,
  `segmentOnApiName` (others → `Unrecognized field`); NoRefresh updates must not send `publishSchedule`.
- Publish: `POST ssot/segments/<1sg id>/actions/publish`; refused while `COUNTING`. Publish to audience took 4–15 min.

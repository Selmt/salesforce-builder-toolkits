# Worked example: medtech sales org sandbox (October 2026)

An employee sales-assistant agent answers from Data 360 (Data Q&A and Apex SQL). Goal: each user sees in Data 360
what they see in core CRM and CRM Analytics. The project kept its policy scripts, helper-transform definitions and an
open-points list in its own repo.

## What went live

| Object | Restricted rule (all users) | Helper |
|---|---|---|
| Account | Owner in role hierarchy OR account territory in the user's territory tree | Territory_Ancestor (~2k rows) |
| Opportunity, Case, Visit, Account Contact | Owner/assigned user/visitor in role hierarchy OR record's account in the user's territory tree | Territory_Ancestor |
| Sales Data (SAP lines, several million rows) | Customer's account in the user's territory tree | Sales_Customer_Territory (several million rows) |
| Sales Data | Customers without CRM account, by country, for the mapped role and roles above | Sales_NonCRM_Customer (~25k), Sales_Country_Access (~100) |

Plus one full-access policy per object for System Administrator and six integration profiles. Helper transforms run
daily in the early morning (local time), within about 30 minutes. Territory streams: full refresh every 10 days.

## Results

| Persona | Accounts (= core) | Agent answer |
|---|---|---|
| Sales rep, one sub-region | ~3k | Count of customers with a given product: ~6% of the admin figure; net sales for the rep's country: ~9% of the admin figure |
| Sales manager, same sub-region | ~29k | Same customer count question: roughly 12x the rep's figure |
| Key account manager, multi-country | ~30k | (SQL) |
| Sales rep, two countries | ~7k | Net sales for one country, in local currency |

## Detours worth knowing (all in GOTCHAS.md)

1. Deny-unless pilot created via API crashed the Policy Builder page → only builder-made shapes since.
2. First Allow rule (pilot users only) emptied Account for everyone else for ~50 minutes → full-access first.
3. Direct-territory rule gave managers 0 accounts; 3-join cap → Territory_Ancestor helper.
4. Stale user-territory row would have given one rep ~900k accounts instead of ~7k → stream full refresh.
5. Sales built "country for roles below the mapped role" from the mapping dataset's name; the real CRM Analytics
   predicate on the sales dataset is territory first, country only for non-CRM customers and for roles above →
   rebuilt.

## Files

`payloads/*_ui_payload.json`: the builder-captured restricted rules as they went live (policyUi shape, ready for
`createPolicy`). `AllDataAccessRuleset_default.json`: the default allow-all policy for reference (do not modify).
Org-specific ids (DMO psed ids, field cfd ids, hierarchy ids, user ids) are replaced with placeholders such as
`<DMO_ssot__Account>` or `<FIELD_Sales_Data.SOLD_TO>`; they differ in every org: recapture, do not reuse.

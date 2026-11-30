# CRM to Data 360 mapping choices for sales agents

Which CRM objects to map to which DMOs when the consumer is a sales agent, a semantic model and row-level
security, and the traps found along the way. From a medtech sales org, October 2026. Object and field
names below are generic (`Sales_Data__dlm`, `ERP_Customer_Id__c`); replace them with yours.

## Principle: map only what is used

Stream what you may need, but map to the data model only the objects the agent, the semantic model or
data governance read. In the medtech org Task, Lead, Campaign, CampaignMember, Order, Asset, Contract and
several custom objects were streamed but not mapped. Each mapping is something to keep in sync.

## Mapping table

| CRM source | DMO | Notes |
|---|---|---|
| Account | `ssot__Account__dlm` (standard) | Add the fields the agent filters on as custom fields (ERP customer id, segment, tier, billing city / country code / postal code). |
| Contact | `ssot__Individual__dlm` and `ssot__AccountContact__dlm` (standard) | Account Contact carries the account link. Individual is not restricted by account-based governance rules. |
| Opportunity | `ssot__Opportunity__dlm` (standard) | The account is `ssot__CustomerAccountId__c`; the standard DMO has no `AccountId`. Add `RecordTypeId__c`, territory id, currency and business fields as custom fields. |
| Case | `ssot__Case__dlm` (standard) | Add `RecordTypeId__c` and reason fields. |
| **Event (visits)** | **`ssot__CalendarEvent__dlm`** and `ssot__Activity__dlm` (standard, "Event DLO Mappings") | The published standard: CalendarEvent carries owner (`OwnerId`), account (`AccountId` → `RelatedAccountId`), `WhatId` → `RelatedItemId`, `WhoId` → `AssignedToId`; Activity is the thin shared layer. Older orgs have a CalendarEvent DMO without those fields (27 versus 37–38). `ssot__Visit__dlm` is the standard target for the CRM **Visit** object, not Event; see Conflicting guidance. |
| EventRelation, TaskRelation | `ssot__ActivityParticipant__dlm` | `RelationId` → `ParticipantId`; the participant type needs a formula column (see `CRM_CONNECTOR.md`, the kit's version returns null). Not `IsWhat` → `ParticipantObject`, which a kit mapping carried. |
| Task | `ssot__Task__dlm` and `ssot__Activity__dlm` | Key on `Id`, never on a custom task number; owner → `AssignedToId`. Keep a custom type field if the standard `Type` is empty in the org. |
| ObjectTerritory2Association | custom `Account_Territory__dlm` (category Other) | No standard DMO for the account → territory link was found (October 2026). |
| User, UserRole, Territory2, UserTerritory2Association | `ssot__User__dlm`, `ssot__UserRole__dlm`, `ssot__SalesTerritory__dlm`, `ssot__UserSalesTerritory__dlm` | Needed for Hierarchy Ingestion and governance. |
| RecordType | custom `Record_Type__dlm` (Other) | Lets SQL and the semantic model tell record types apart by name (for example two opportunity types sharing one object). |
| DatedConversionRate | custom `Currency_Rate__dlm` (Other) | CRM dated exchange rates for conversion; see below. |
| ERP sales lines (Ingestion API or CRM Analytics output) | custom `Sales_Data__dlm` | The fact table; see the profiling checklist below. |

For standard DMO API names and categories, see `../data360-reference/ssot-dmo-catalog.md`.

## Currency conversion with DatedConversionRate

When the org uses Advanced Currency Management, the dated rates are already in CRM:

1. Stream `DatedConversionRate` (category Other) and map it to a small custom DMO with ISO code, rate,
   `StartDate` and `NextStartDate`. Rates are units per one corporate-currency unit.
2. Join the fact to the rate DMO on currency. This is many-to-many (one row per rate period), so the
   calculation must keep only the period where the line's date falls in `[StartDate, NextStartDate)`.
   Then divide the local amount by the rate. Done that way the join adds no duplicates; totals matched SQL
   to within floating-point rounding.
3. Currencies with no rate drop out of converted totals. List them (one currency with about 10k lines
   in the medtech org) and say so in the model's caveats.
4. Rates refresh with the CRM stream. Check when dated rates were last maintained in CRM; a sandbox copy
   can be years old.

Without conversion, never add local-currency amounts across countries: one unconverted global total came
to trillions. Agents and Apex should group by currency.

## Non-key joins limit data graphs

ERP facts usually reach Account on an ERP customer number (`Sales_Data__dlm.Sold_To__c` →
`ssot__Account__dlm.ERP_Customer_Id__c`), not on the Account primary key. Such a ManyToOne relationship
works for SQL, semantic models and governance helper transforms, but:

- **real-time data graphs do not follow it**, so a graph rooted on Account will not include the sales;
- accounts with an empty ERP id never link (tens of thousands in the medtech org);
- measure the match rate before trusting totals (88% of sales customers matched globally, 96% of one
  country's net sales) and check that no ERP id is shared by two accounts.

If data graphs or real-time lookups matter, add the Account id to the fact during ingestion or in a
transform.

## Territory

- An account can sit in several territories, so never sum territory totals into a parent total; count
  distinct accounts.
- Run full refreshes on Territory2 and UserTerritory2Association: upsert streams keep deleted
  assignments, and one stale "global" assignment gave a rep nearly every account. Details in
  `../data360-governance-toolkit/GOTCHAS.md`.
- Managers see the territories below theirs: flatten the hierarchy in a helper transform rather than
  recursing in Apex or in a policy.

## Record types

Add `RecordTypeId__c` to Opportunity, Case and Visit mappings and relate it to the Record Type DMO. Agent
logic that depends on the record type (patient cases versus deals, service tickets versus complaints,
visit types by profile) then works in SQL and in the semantic model by name rather than by hardcoded ids.

## Profile the fact table before designing actions

Run these checks as an admin in Data 360 SQL before writing the first action:

- **Grain:** is the unique id really unique, and is there a row-count column that is always 1? One row
  per transaction line means every question is an aggregation.
- **Snapshots:** is there a refresh flag ("latest refresh")? If several snapshots coexist, sums
  double-count.
- **Currency:** local or corporate? See above.
- **Measures:** are there two "net sales" measures distinguished by a flag (for example order-backed
  versus invoice-only lines)? Confirm with the business which one their dashboards call "net sales"
  before the agent uses either.
- **Date range:** test questions that ask for a period the data does not cover return nothing for
  everyone, which looks like a permission problem.
- **Aggregate sizes:** count rows at customer × brand × month and at one row per customer to decide
  between a Calculated Insight and Copy Field.

## Connect API notes for mapping

- Add custom fields to a standard DMO with `PATCH /ssot/data-model-objects/{dmo}`.
- List existing custom relationships with
  `GET /ssot/data-model-objects/{dmo}/relationships?creationType=Custom&limit=200`. Standard DMOs have
  more than 20 relationships, and the default page hid custom ones, which led to duplicate creates.
- Adding a field to an existing CRM stream is UI-only (October 2026); then add it to the mapping.
- Use `CreatedDate` as the event time for engagement-category CRM streams.

## Measuring Coworker adoption from the usage DMO

The official guide ([Query Agentforce Coworker Usage and Adoption Data in Data 360](https://developer.salesforce.com/docs/data/agentforce-coworker/guide/agentforce-coworker-query-usage-data.md))
counts adoption from `AiAgentGenerativeAiUsage_std__dlm` with
`GenAiGatewayFeatureName__c = 'AgentforceCoworker'` and `COUNT(*)` as "requests" or "prompts". The
active-user and active-day figures from those queries hold up. Three things in the queries don't, checked
read-only in one demo org (Data 360 SQL, 2026-10-30; 302 Coworker usage rows, 3 users):

- **The filter misses rows.** Action rows (`Agentforce_CustomAction`, skip reason `COWORKER_METERING`)
  and turn rows (no usage type, skip reason `INTERACTION`) leave `GenAiGatewayFeatureName__c` empty and
  carry `AgentforceCoworker` only in `FeatureDescriptorName__c`. Filter on either field.
- **`COUNT(*)` isn't a request count.** One request writes several prompt rows, plus action and turn rows:
  the guide's query gave 75 "prompts" for 17 turns for one user and 203 for 64 for another (about 3–4×).
  Count `COUNT(DISTINCT "AiAgentInteractionId__c")` instead. Turn rows can't replace it: there were 21
  against 86 distinct turns, and they started only in mid-September. 12 rows had no interaction ID, so
  the distinct count runs slightly low.
- **`UserId__c` can be the text `NOT_SET`** (24 of 302 rows), which `COUNT(DISTINCT UserId__c)` counts as
  a user. Keep only `005…` IDs, else take the session's `USER` participant
  (`ssot__AiAgentSessionParticipant__dlm`, `MIN` per session); that resolved 15 of the 24, and the other
  9 had no session participant either.

Also: the billed rows (`TenantConsumptionInsights_std__dlm`, `FeatureDeveloperName__c = 'AgentforceCoworker'`)
are prompt rows only and had an empty `UserIdentifier__c` on all 246, so per-user billed figures need the
usage row with the same ID. Usage history starts when Audit & Feedback was enabled, so a "last 90 days"
window can be shorter than it says. User names: Apex or the browser can resolve `005…` IDs; a Data
Transform to the User DMO is only needed for a Data 360 report.

## Conflicting guidance

### 1. Which DMO for CRM Event (added 2026-11-01)

| Source | Finding |
|---|---|
| Medtech sales org, October 2026 | Event mapped to `ssot__Visit__dlm`, because `ssot__Activity__dlm` had about 10 fields and no account. |
| developer.salesforce.com, "Event DLO Mappings" and "Visit DLO Mappings" (read 2026-10-30) | Event maps to `ssot__CalendarEvent__dlm` (35 pairs including owner and account) plus `ssot__Activity__dlm`; Visit's standard source is the CRM Visit object. |
| Pharma org sandboxes, 2026-10-30 | The standard CalendarEvent mapping applied over REST: 30 pairs, owner on every row, accounts filled. |

**Recommendation:** use the standard CalendarEvent mapping when the org's CalendarEvent DMO has the owner and
account fields. Fall back to Visit only on an older DMO version that lacks them, and say so in the design.

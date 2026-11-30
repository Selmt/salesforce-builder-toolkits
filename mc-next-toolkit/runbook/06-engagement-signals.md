# 06 — Engagement Signals

## What an Engagement Signal is
A named definition on top of an **engagement-category DMO** (e.g. Email Engagement, Website Engagement, Product Browse
Engagement, or a custom engagement DMO fed by the Ingestion API) that describes one kind of action by an individual:
web click, email open, PDF download, product view, offer feedback. Requirements: the DMO is Ready, related to
Individual, and has an individual id and a timestamp.

Setup objects (Salesforce core, visible via SOQL):

| Object | Holds |
|---|---|
| `EngagementSignal` | name, developer name, data space, status, description |
| `EngagementSignalJoinDim` | relationship path to dimensions (e.g. product / item) |
| `EngagementSignalMetric` | metrics on the signal (aggregate function, e.g. count / sum) |
| `EngagementSignalCmpndMetric` | compound metrics (numerator metric, denominator metric, operator, formula), e.g. click rate |

Configuration is **UI only** (Data 360 / Personalization setup "Engagement Signals"): no Connect API endpoint and no
Metadata API type. Move between orgs with data kits (component type `EngagementSignal`, next to
`PersonalizationObjective` / `PersonalizationRecommender`).

## Where they are used

| Consumer | How | Notes / traps |
|---|---|---|
| **Salesforce Personalization recommenders** | Objective-based recommenders take signals as inputs (e.g. product browse, web search). | The signal must be in the selected **Profile Data Graph** and related to the **item Data Graph**, otherwise "No Engagement Signals available". Filter the signal (e.g. `Engagement Type = websiteItem`). |
| **Automation Event-Triggered Flows** | Tick "Make this engagement signal available in Flows"; the signal appears in the Automation Event library and starts a Flow per event, in near real time. | Needs the `Custom Automation Event Flow User` permission; in some sandboxes/trials it is not provisioned (support case). No records ingested → no runs. Corrupted Wait metadata made flows silently not trigger (fixed by a new version without the Wait). |
| **Wait Until Event** in Flows | A custom signal can resume a waiting interview (like the OOTB email open / bounce events). | The event must happen **while** the interview waits; it is not a history check. |
| **Marketing Intelligence attribution** | Choose any signals as touchpoints for multi-touch attribution models. | B2B Analytics for Marketing uses preset signals only. |
| **Agents** | "Get Engagement Signals" action (AutoForwarder replies sub-agent); Account Discovery Agent summarises account engagement. | |

## What they are not for
- "Has this person already received email X?" — use segment membership / a Calculated Insight on
  `ssot__EmailEngagement__dlm` + Flow DMOs (field reports, Aug 2026).
- Account-level orchestration: signals are individual-based; account context still needs the patterns in `runbook/01`.

## Patterns
- **Real-time follow-up**: custom engagement DMO (Ingestion API) → signal "available in Flows" → Automation
  Event-Triggered Flow → Send Email (individual-based recipient, so engagement and click token carry a person id).
- **Re-engagement / browse**: signal on Website Engagement filtered to product views → Flow or recommender.
- **Rates for content decisions**: metric (count of sends) + metric (count of clicks) → compound metric (click rate).

## Worked example (B2B foodservice portal, Oct 2026)
- Neither the preprod nor the dev sandbox had any signals; the setup objects exist but are empty.
- Candidate uses: real-time follow-up Flows on clicks/custom events (individual-based, so the click token carries a
  person id); abandoned browse on GA4 product views already landing in `ssot__WebsiteEngagement__dlm`; click-rate compound
  metrics as content rules.
- Not a fix for account-level orchestration (signals are individual-based) or for "already received email X" checks.
- A previous Salesforce Personalization production setup at the same customer hit hanging configuration screens and signals missing from the
  attribution group picker — check provisioning and the `Custom Automation Event Flow User` permission first.

## Check an org

```sql
SELECT Id, DeveloperName, Status, Description FROM EngagementSignal
SELECT Name, AggregateFunction, EngagementSignal.DeveloperName FROM EngagementSignalMetric
SELECT Name, Operator, CompoundMetricFormula FROM EngagementSignalCmpndMetric
```

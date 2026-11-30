# Marketing Cloud Next Toolkit

How to build account-based and person-based sends in **Marketing Cloud Next (MC Next) on Data 360**,
personalise emails, landing pages and forms from Data Graphs, and test it all headlessly with one
controlled recipient. Distilled from a B2B consumer-goods foodservice build, Oct 2026: segments on
Unified Account, activation-triggered Flows, Data Graph hydration tests, `sftoken` landing-page identity,
and programme sign-up forms.

## Contents

| Path | What it is |
|---|---|
| `AGENT_INSTRUCTIONS.md` | Rules to paste into an agent prompt / `AGENTS.md` / Cursor rule: safety (one-recipient sends, deactivate after send), the identity contract, and the traps that silently break a test. |
| `runbook/01-audience-grain-and-activation.md` | Which object to segment on and which to activate on, what each produces (rows, keys, contact point, engagement id), the account × person custom DMO pattern. |
| `runbook/02-data-graph-personalization.md` | Start-element graphs vs explicit Get Data Graph, root-key matching, the 5-hop budget, graph roots on custom DMOs, CMS expression syntax for direct and related fields, activation-data merge fields. |
| `runbook/03-forms-and-landing-pages.md` | Landing page and form content by API: copy across orgs, escaping, brand/image references, expressions, publish order, Form-Triggered Flows, saving submissions, what lands in Data 360. |
| `runbook/04-flows-and-test-sends.md` | Activation-triggered and Form-Triggered Flows by Metadata and Tooling API, guarded one-recipient sends, dry publishes, polling the send log, deactivation. |
| `runbook/05-gotchas.md` | Symptom → cause → fix list. Read before touching a live org. |
| `runbook/06-engagement-signals.md` | Engagement Signals: what they are, setup objects, use in recommenders, Automation Event-Triggered Flows, Wait Until Event, attribution and agents; what they are not for. |
| `runbook/07-personalization-howto.md` | Practical how-to: which data source per send type, exact syntax for activation data (encoded field names, list fields) and Data Graphs (start vs lookup sources), links (`encodeURIComponent`, `concat` workaround), form pre-fill and opaque links, testing without preview, engagement Ids, common errors. |
| `runbook/08-email-content-by-api.md` | Drag-and-drop emails by API: the block tree the Email Builder edits, external images by URL, escaping and PUT quirks, the internal-only folder API, missing view-in-browser, and what an MCE → MC Next email migration converts automatically (2026-10-31). |
| `runbook/09-b2b-analytics-prerequisites.md` | B2B Analytics for Marketers without the Sales data kit: the seven install flags, the required DMO fields, `validate-dmo-fields` (unprefixed names), placeholder lakes that don't count, stream categories and mapping pairs for Opportunity, User and Event (2026-11-01). |
| `runbook/11-coworker-campaign-flow.md` | End-to-end campaign flow in Coworker (review → segment → brief → copy): which agents, build order for a new org, the routing between a semantic-model analyst and Data Q&A, what works and what doesn't (segment creation through Coworker, 2026-11-09). |
| `scripts/` | Test tools that print one-screen summaries, driven by a project config (`templates/mcnext_config.example.json`): `render_check.py` (email rendering in Gmail and Outlook.com), `form_test.py` (live form submit plus record checks), `flow_version.py` (next Form-Triggered Flow version from the repository file), shared `mcn_common.py` (2026-11-17). |
| `templates/coworker-skills/` | Fill-in Coworker skills for that flow: Answer Data Questions, Campaign Review, Build Segment (with the attribute table it needs), Campaign Brief and Copy, Plan the Next Campaign, shared rules. |
| `templates/` | Fill-in payloads: activation bodies (UA→UI, UA→UA with email ordering), guarded send Flow, Form-Triggered Flow Tooling body, contact-lookup subflow, CMS expression snippets, graph rooted on a custom DMO. |
| `examples/b2b-account-contact-personalisation.md` | Worked example: the B2B account × contact tests and results. |

## Quick start

1. **Read `runbook/05-gotchas.md`.** Most "it doesn't work" moments are known gaps.
2. **Decide the send grain** with `runbook/01`: one email per person, per account, or per account × person.
   The activated object determines the key, the contact point, what MC Next logs as recipient and what the
   click token carries.
3. **Decide where personalisation data comes from** (`runbook/02`): activation attributes (reliable today),
   a Start-element Data Graph whose root equals the activated key, or a landing-page graph resolved from
   the click token.
4. **Build test assets** with one controlled recipient (`runbook/04`): dry publish without an active Flow,
   check the audience row, activate a guarded Flow, publish once, poll the send log, deactivate.
5. **Forms**: follow the publish order and save submissions in the Flow (`runbook/03`).
6. **Record ids and results** in the project doc after each test.


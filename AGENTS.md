# Salesforce toolkits — instructions for AI agents

This repository holds field-tested learnings for Data 360, Agentforce, Tableau Next, Coworker, and related Salesforce builder work. Use it as the first source before acting, ahead of your own memory and ahead of
older skills or notes.

## How to use a toolkit

1. Pick the folder from the router below. If several match, read each one.
2. Read, in this order: `README.md`, `AGENT_INSTRUCTIONS.md`, `GOTCHAS.md` (where present).
   Then open only the runbook, lesson or template the task needs.
3. Check the "Conflicting guidance" section of the file you rely on. It names the recommended
   approach, the superseded one, and when the other still applies.
4. Findings are dated (for example " (Oct 2026)"). If the fact you depend on is older than
   about three months, say so and suggest re-checking it.
5. Templates use placeholders (`<ORG_ID>`, `<SOURCE>`, `user@example.com`). Fill them from the
   current project, never from another customer's values.
6. If something you learn contradicts a toolkit, tell the user and propose an update to that
   toolkit, with the date and source, rather than silently working around it.

## Router

### Data 360

| When the task involves | Read |
|---|---|
| Document RAG and structured retrieval / grounding: files (PDF SOPs, guidelines, decks), Agentforce Data Libraries (`sf agent adl`), Intelligent Context, S3 ingestion, search indexes on UDMOs **and** structured DMOs (including **custom code chunking** via `SearchIndexChunking` Code Extension Functions), retrievers (NoCode / Ensemble / Custom SQL), **Retriever Actions** (Beta: retriever as agent action, no prompt template), Enterprise Knowledge limits, approved-claims / regulated short-text retrieval | `data360-contextengine-toolkit/` (formerly `data360-unstructured-toolkit/`) |
| Moving Data 360 config between orgs, data kits, data graphs, DMO mappings, computed-key streams, teardown, key qualifiers, Calculated Insight SQL, Connect API auth, identity resolution rulesets (match rules, filters, runs, duplicate lookups in Apex, deleting), Einstein Studio no-code models (create and train a clustering or other predictive model) | `data360-devops-toolkit/` (identity resolution: `runbook/identity-resolution.md`; models: `runbook/predictive-models.md`) |
| Code Extensions (BYOC, custom PySpark), the Calculated Insight "missing zero" problem | `data360-byoc-toolkit/` |
| Semantic data models: relationships, calculated measures/dimensions, metrics, logical views, semantic queries, AI readiness | `data360-semantic-layer-toolkit/` |
| Semantic enrichments (business-rule statements for the Data Q&A agent) | `data360-semantic-enrichments-toolkit/` |
| Row-level security, data governance policies, Policy Builder | `data360-governance-toolkit/` |
| Salesforce hosted MCP (including Data 360), Headless Toolkit App, third-party Agent Identity, agent scopes, Cursor OAuth, legacy ECA migration and registration API checks | `data360-hosted-mcp-toolkit/` (start with `README.md`; automation: `AUTOMATION.md`) |
| Standard DMO names, Connect REST endpoints and the OpenAPI spec | `data360-reference/` |

### Agentforce & Coworker

| When the task involves | Read |
|---|---|
| Agent Script, `.agent` files, actions and their inputs/outputs, publishing an agent, prompt template activation, agent preview/testing, employee agents, voice, Lightning type cards, access to the Agentforce Optimization / Observe & Optimize dashboards, how the Agentforce analytics app computes its KPIs | `agentforce-toolkit/` (start with `lessons/README.md`; refresh official docs with `update-agent-script-docs.sh`) |
| Agentforce Service Assistant (`ServicePlanner`): embedded Case / Messaging / Voice sidebar (`runtime_service_plan:servicePlan`), Dynamic Plans vs Guidance Plans, Eligibility Flows, `SRA_runtimeGroundingData` / `currentRecordId`, ServicePlanner User execution identity, `DefaultEinsteinHyperClassifier` router truncation fix, clickable links, feedback & Service Insights | `service-assistant-toolkit/` (start with `README.md`, `AGENT_INSTRUCTIONS.md`, `GOTCHAS.md`; official Help index in `references/salesforce-help.md`) |
| Agentforce Coworker, employee sales assistants, Coworker user access, Coworker skills (AI Skills: create by API, publish, activate), the Data 360 CRM connector permission set, CRM data streams | `coworker-toolkit/` (skills: `SKILLS.md`) |

### Analytics, Marketing & Personalization

| When the task involves | Read |
|---|---|
| Tableau Next visualizations, dashboards and Data Apps | `tableau-next-toolkit/` (email campaign dashboards: `runbook/email-dashboards.md`; Data Apps: `runbook/data-apps.md`; model: `data360-semantic-layer-toolkit/`) |
| Marketing Cloud Next: end-to-end campaign flow in Coworker (skills, agent routing, `runbook/11`), segments, activations, data graph personalisation, forms, landing pages, test sends, reusable content blocks / Controlled Editing, B2B Analytics for Marketers prerequisites (Sales/Events data kit, required DMO fields) | `mc-next-toolkit/` |
| Salesforce Personalization: website (Website connector, sitemap, Web SDK), pop-up campaigns by API, and the product map (recommenders, item data graphs, engagement signals, experiments, calculated affinity, mobile / agent / email / batch / server-side channels) | `salesforce-personalization-toolkit/` |

### Industry, Delivery & Developer Tooling

| When the task involves | Read |
|---|---|
| Life Sciences Cloud (LSC) data model: which LSC objects exist for a feature (visits, product catalog, account management, territory, segmentation, samples, consent, plans), what to populate when migrating a legacy CRM into LSC, loading LSC with Bulk API (keys, load order, gotchas), the official LSC data model guides | `lsc-data-model-toolkit/` (start with `INDEX.md`; read `GOTCHAS.md` before loading) |
| Architecture, process, data or security diagrams (C4, BPMN, UML, ERD, DFD), a full architecture set, low-level views from code, Figma / Lucid diagrams | `architecture-diagramming-toolkit/` (read `GOTCHAS.md` before drawing) |
| Turning Markdown into a client-readable Google Doc | `google-docs-toolkit/` |
| POC / demo videos: storyboard and talk track, recording Agentforce or Salesforce UI, narration (ElevenLabs), captions, FFmpeg assembly, video QA | `poc-video-toolkit/` |
| Cursor AI usage and cost: usage CSV export, cost per project / client / month, spend next to deal return, what drives token cost, reducing usage (context size, rules, MCP servers, model choice) | `ai-usage-toolkit/` |
| Syncing MCP server config from Cursor to Claude Code / VS Code | `mcp-sync/` |

## Safety rules that apply everywhere

- Confirm the target org before any deploy, publish, delete or data change; prefer dry runs.
- Read back every object you create or delete; Data 360 reports success for work that didn't
  happen, and deletes are asynchronous.
- Never write credentials, tokens or org-specific secrets into files or commits.
- Data 360 queries and checks: query the **DMO** (`<name>__dlm`), never the DLO (`<name>__dll`), when you
  verify data, count rows, check fill rates or test retriever / agent SQL. The DMO is what agents, retrievers,
  governance policies and users see, and it carries the mapped column names. Only query a DLO to debug a stream
  or mapping itself, and say so first (2026-12-02: a fill-rate check was run on DLOs and the user rejected it).
- Data 360 categories: the data lake object (stream) decides, the DMO follows. Choose a stream's category
  (Profile, Engagement, Other) by what the data is. A DMO has no category until the first DLO is mapped to it and
  then inherits that DLO's category. If a DMO already shows a category, something is mapped to it: list its
  mappings before drawing any conclusion. Never derive a stream's category from a DMO, and that includes a
  DMO documentation page or a DMO catalog entry: orders, order items, cases, tasks, events, survey responses,
  mailings and transactions are Engagement on `CreatedDate` whatever a DMO page says (2026-10-30: CRM Order was
  wrongly streamed as Other because the Sales Order DMO page said "Other", and had to be rebuilt). Records that are
  updated in place are not events: CRM Opportunity is **Other** and User is **Profile** (2026-11-01, Sales Cloud
  bundle categories); a calendar Event is Engagement on `CreatedDate`, not on `ActivityDateTime`.

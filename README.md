# Toolkits

Cross-customer, reusable material: agent instructions, MCP setup guides, runbooks and payload
templates that apply to any engagement rather than one org. Customer-specific work stays in its
own project folder.

## How to use it

The material works best when your AI agent reads it directly instead of copies of it living in
skills or prompts: one source of truth, and the agent sees the dated findings and the "Conflicting
guidance" notes, not a summary.

1. **Get the files.** Clone the repo, or download a release archive from GitHub Releases.
2. **Tell your agent to check it.** Paste the block below into your user-level instructions
   (Cursor: a user rule; Claude Code: `~/.claude/CLAUDE.md`; other tools: `AGENTS.md`), with the
   path changed to where you put the repo:

   ```markdown
   # Salesforce toolkits — check before acting
   Before Data 360, Agentforce, Tableau Next, Coworker, Marketing Cloud Next or related work, read
   ~/path/to/Toolkits/AGENTS.md, pick the matching toolkit folder from its router, and follow it
   (README.md, then AGENT_INSTRUCTIONS.md, then GOTCHAS.md). The toolkit wins over memory and older
   skills; check its "Conflicting guidance" section and the dates on findings.
   ```

   Working inside the repo itself needs nothing: `AGENTS.md` (and `CLAUDE.md`, which imports it)
   load automatically.
3. **Optional: a skill per toolkit.** If you rely on skills auto-triggering, keep them thin: a
   description with the trigger words and error strings, and a body that only says which toolkit
   files to read. Don't copy content into the skill; copies drift.
4. **Feed back.** When something has changed, update the toolkit file with the date and source,
   and move the old statement to its "Conflicting guidance" section.

Without an agent, start at each toolkit's `README.md`.

## Contents

### Data 360

| Toolkit | What it covers |
|---|---|
| `data360-contextengine-toolkit/` | Data 360 retrieval / grounding (search indexes + retrievers) over unstructured files **and** structured DMOs: S3 ingestion and dedup, per-file metadata, Docling/LLM parser indexes, NoCode / Ensemble / Custom SQL retrievers, Enterprise Knowledge limits, approved-claims pattern. Playbook and gotchas. Formerly `data360-unstructured-toolkit/`. |
| `data360-devops-toolkit/` | Moving Data 360 configuration between orgs and tearing rehearsal orgs down: pipeline concepts (selection files, presets, dry run/apply bound to a target URL, drift, protected orgs), the hybrid route (data kits only for streams the Connect API can't create), data graphs via `POST /ssot/data-graphs`, computed-key streams, partial deploys, Connect-only DMO-first teardown, field fidelity and UI-only key qualifiers, Calculated Insight SQL quirks, client-credentials auth and measured timings. |
| `data360-byoc-toolkit/` | Building, deploying, running and troubleshooting a Data 360 Code Extension (BYOC / custom PySpark). Centered on the one-to-one decision-facts pattern that fixes the Calculated Insight "missing-zero" problem, the headless REST provisioning recipe (`ssot/data-transforms`), and the managed-runtime gotchas. Includes the agent instructions, Cursor rule, config/entrypoint/POST templates, and two worked examples (DMO-to-DMO decision facts, DLO-to-DLO XML parse). |
| `data360-semantic-layer-toolkit/` | Building, extending, repairing and verifying Data 360 semantic data models through Connect REST: field naming, relationships (PUT only), cycles, fan-out and logical views, the calculated-field formula grammar, metrics the Tableau Next UI can open (full-PUT updates, `additionalDimensions` superset), locks on app-managed models, semantic queries reconciled against SQL, AI readiness (`agentEnabled`, `businessPreferences`, the split 255-character limit), and which REST/MCP surfaces lack semantic-model tools. REST helper, payload templates and an idempotent sales-model example. |
| `data360-semantic-enrichments-toolkit/` | Adding business rules (semantic enrichments, formerly semantic context) to Data 360 objects so the Data Q&A agent queries them correctly: enabling the feature, the hidden `standard-SemanticContext` tab and the licence-free permission set that shows it, a script that lists/loads/deletes statements through the page controller while the Connect API is gated, statement-writing checklist, gotchas, and a 15-statement worked example for an SAP sales object. The script also exports statement sets and tests questions (`ask`, prints the Data Q&A SQL). |
| `data360-governance-toolkit/` | Row-level security in Data 360 that mirrors core CRM and CRM Analytics: policies created through the Policy Builder's own controller (the public API is gated), rules captured from the real builder with the save blocked, full-access-first rollout with an admin-count watch, helper transforms for territory/role roll-up and country-by-role, a CRM Analytics predicate reader, gotchas (lockout, builder crash, 3-join cap, stale territory data) and a medtech sales worked example. |
| `data360-hosted-mcp-toolkit/` | Connecting Cursor to the Salesforce-hosted Data 360 MCP server: deployable `Data 360 REST` External Client App metadata (OAuth + PKCE, Cursor callback URLs), the manual enablement steps per org, `mcp.json` entries for production and sandbox, and gotchas. |
| `data360-reference/` | Reference material for Data 360 data-model design. `ssot-dmo-catalog.md` lists every standard SSOT DMO from the DMO mapping guide with its verified API name, category and doc link, plus useful standard DMOs that the guide page omits and the naming conventions (`ssot__`, `_std__dlm`, unified-individual names per ruleset). `connect-api/` holds the Connect REST OpenAPI refresh script and endpoint index. |

### Agentforce & Coworker

| Toolkit | What it covers |
|---|---|
| `agentforce-toolkit/` | Agent Script documentation refresh script (`update-agent-script-docs.sh`) plus `lessons/`: ten short lessons from real builds, mostly employee agents — action input/output declarations, deterministic write gates, page context, prompt template activation (`activeVersionIdentifier`), publishing without forking (`--skip-retrieve`), preview and testing, employee voice (flat V1 block on mobile), Data 360 answer surfaces, custom Lightning type cards, and acting for another user. Each lesson gives the rule, the error text, a placeholder snippet and the date found, with conflicting guidance resolved in place. |
| `service-assistant-toolkit/` | Agentforce Service Assistant (`ServicePlanner`) embedded on Case, Messaging Session, and Voice Call pages: Dynamic vs Guidance Plans, Eligibility Flows, `SRA_*` context variables, ServicePlanner User execution identity, router model selection (avoiding `DefaultEinsteinHyperClassifier` prompt truncation), native vs custom Apex grounding, clickable links, feedback/Service Insights, and an indexed guide to the official Salesforce Help tree (`service.sp_intro.htm`). |
| `coworker-toolkit/` | Agentforce Coworker and employee sales assistants on Data 360: user access (the "Agentforce Coworker User" label is both a permission set and a permission set group; only the group works for non-admins), employee-agent and Data Q&A access permission sets, the two Unmetered User-Based AI paths, the CRM connector permission set (`sfdc_a360_sfcrm_data_extract`) and three ways to grant it, CRM stream creation via the Connect API, when Coworker hands off to a custom agent (search indexes can't sum or rank; ~14 chunks per row), CRM-to-Data-360 mapping patterns for sales agents, templates and a demo/test checklist. |

### Analytics, Marketing & Personalization

| Toolkit | What it covers |
|---|---|
| `tableau-next-toolkit/` | Tableau Next visualizations and dashboards on Data 360 semantic models via the native REST API: why REST rather than the Metadata API, API versions, the read–strip–update loop, empty dashboard then attach widgets, required visualization style fields, KPI cards as native metric widgets, percentage display, blank-dashboard diagnosis, and design patterns for honest KPIs. v67 body generator, REST helper with backups, templates and a worked service dashboard. |
| `mc-next-toolkit/` | Marketing Cloud Next on Data 360: choosing segment/activation grain (Unified Account, Unified Individual, Account Contact, custom account × person DMO), what each produces (rows, contact point, engagement id, click token), Data Graph personalisation (root-key matching, graphs on custom DMOs, CMS expression syntax, activation-data merge fields), landing pages and forms by API (copy, escaping, publish order, Form-Triggered Flows via Tooling, saving submissions), guarded one-recipient test sends, and a gotcha list. Worked example: a B2B consumer-goods portal. |
| `salesforce-personalization-toolkit/` | Standing up Salesforce Personalization on a website via the Data 360 Website connector: solution design (page types, event model, identity + party identification), REST recipes for sitemap/schema/streams/mappings including teardown of a broken web stream, Playwright-based validation, a gotcha list, and sitemap/schema/capture templates with a healthcare-professional portal as worked example. |

### Industry, Delivery & Developer Tooling

| Toolkit | What it covers |
|---|---|
| `lsc-data-model-toolkit/` | Life Sciences Cloud data models: refreshable index of the 43 official data model guides (`scripts/refresh-docs.sh`), how to choose which LSC objects to populate from a legacy CRM, load order and keys with zero schema changes, and the traps hit in a pilot (CRLF line endings, polymorphic `ContactPointAddress` parent header, linked address inserts, single-value `ProviderAffiliation.Role`, `EngagementTopic` and product-model limits). |
| `architecture-diagramming-toolkit/` | Drawing architecture diagrams with proper notations: the architecture diagramming playbook (C4 / Salesforce Diagrams, BPMN, UML, ERD, DFD, trust boundaries, Agentforce anatomy and runtime views, review checklist), agent instructions, Mermaid templates with header and legend, a render check, and a worked Agentforce + Data 360 container diagram. |
| `google-docs-toolkit/` | Turning Markdown into a client-readable Google Doc through the Google Workspace MCP: a converter that adds inline styles so spacing, headings, table headers and call-outs survive the import, the import and in-place editing workflow (`batch_update_doc`), why internal links and a generated contents list do not work and the native table of contents the user inserts instead, a gotcha list, and a pre-share client checklist. |
| `poc-video-toolkit/` | Producing truthful, sub-five-minute executive demo videos of an Agentforce / Data 360 POC: storyboard and talk track for approval, evidence levels and labels, silent live-proof capture of the Salesforce UI (hard gates before record, semantic targeting, completion detection, container scrolling, Edge CDP profile), ElevenLabs v3 narration, captions, FFmpeg assembly at 1280×720, privacy and QA checklists, app-context and backstage capture, architecture explainer videos, and a dated gotcha list. |
| `ai-usage-toolkit/` | Measuring Cursor agent usage and cost per project and per client, identifying token-cost drivers, and reducing spend without losing output: usage CSV + local transcript reporting (`scripts/usage_report.py`), Claude Code plugin/skill usage audit (`scripts/skill_usage.py`), client mapping template, and an always-applied `usage-coach.mdc` rule. |
| `mcp-sync/` | Two scripts that copy MCP server definitions from `~/.cursor/mcp.json` into Claude Code and VS Code. Read its README before running: the Claude script passes server env/header values on the command line. |

## Conventions

Each toolkit is a self-contained folder that can be shared or packaged without further explanation.
That means it should carry:

- a `README.md` describing the contents and a quick start
- the instruction text to give an AI agent, in a form that can be pasted into a system prompt,
  `AGENTS.md` / `CLAUDE.md`, or dropped into `~/.cursor/rules/`
- an MCP setup guide naming the exact servers, tools, auth steps and known quirks
- templates with placeholders rather than one customer's values
- optionally, a worked example showing the expected depth of output


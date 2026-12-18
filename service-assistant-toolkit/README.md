# Service Assistant Toolkit

Field-tested playbook and reference for **Agentforce Service Assistant** (`ServicePlanner`), the
embedded Service Console assistant that generates **Dynamic Service Plans** and **Guidance Plans**
and supports rep follow-up chat across **Case**, **Messaging Session**, and **Voice Call** record
pages.

Use this toolkit alongside [`agentforce-toolkit/`](../agentforce-toolkit/README.md) (for Agent
Script syntax, action I/O, prompt activation, and CLI publishing) and
[`data360-contextengine-toolkit/`](../data360-contextengine-toolkit/README.md) (for Data 360
Search Indexes, Retrievers, and Grounding).

## Contents

| Path | What it is |
|---|---|
| `README.md` | Overview, when to use Service Assistant vs an Employee Agent, and quick-start checklist. |
| `AGENT_INSTRUCTIONS.md` | Step-by-step instructions for AI coding agents building, customizing, testing, and troubleshooting Service Assistant (`ServicePlanner`). |
| `GOTCHAS.md` | Dated, field-verified gotchas covering router models, context variables (`SRA_*`), running user identity, clickable links, feedback, and unsupported tooling. |
| `references/salesforce-help.md` | Indexed reference to the official Salesforce Help documentation tree starting at [Agentforce Service Assistant](https://help.salesforce.com/s/articleView?id=service.sp_intro.htm&language=en_US&type=5). |

## Service Assistant vs Employee Agent (Choose the Right Surface)

| Dimension | Service Assistant (`ServicePlanner`) | Employee Agent (Top Agentforce Panel) |
|---|---|---|
| **Where it runs** | Embedded Lightning record-page component (`runtime_service_plan:servicePlan`) on **Case**, **Messaging Session**, and **Voice Call** only. Cannot open in the top-right Agentforce header panel. | Dockable top-right Agentforce header panel on any Lightning page. |
| **Proactive plans** | Pre-generates **Dynamic Plans** or **Guidance Plans** on record open (Case) or live transcript utterances (Messaging / Voice) via Eligibility Flows. | Reactive only (rep types a prompt). |
| **Running user** | Dedicated **ServicePlanner User** (technical agent user). Apex `UserInfo.getUserId()` resolves the agent user, not the human rep. | Runs in the logged-in employee's user context (no agent user). |
| **Context variables** | `SRA_runtimeGroundingData`, `SRA_runtimeRelatedRecordContext`, `SRA_runtimeContextEntity`, `Adaptive_ConversationHistory`, `currentRecordId`. | `currentRecordId`, `currentObjectApiName`, `currentPageType`. |
| **Feedback (Dec 2026)** | Native thumbs up/down on **Case Plan Summary** (`GenAIFeedback`); step-level / chat / Voice native thumbs ship with the **ACC panel** (targeted Q1 2027). | Native per-turn thumbs up/down out of the box (`GenAIFeedback`). |
| **Testing & Observability (Dec 2026)** | Testing Center, Agent Analytics, Observability, and Session Tracing are **not supported** for Service Assistant; use Service Insights dashboard for Case plan ratings and CLI `--use-live-actions` + real Case/Voice UI testing. | Supported for standard employee agents. |

## Quick-Start Build Checklist

1. **Prerequisites & permissions:** Enable Einstein Generative AI, Data 360, Agentforce, and Service Assistant in Setup → Service Assistant (`service.sp_start_setup.htm`). Assign Service Assistant Admin / User permission sets and verify the dedicated **ServicePlanner User** has access to required objects, fields, Apex classes, Flows, and Data 360 retrievers.
2. **Eligibility Flows:** Configure Case Eligibility Flow (and Messaging / Voice Eligibility Flows if using real-time channels) so plans trigger only on in-scope records.
3. **Agent authoring (Next-Gen Builder / Agent Script):**
   - Start from the **Service Assistant** template (API type `ServicePlanner`).
   - Check the router model in `start_agent agent_router` — **do not leave `DefaultEinsteinHyperClassifier`** (see `GOTCHAS.md` #1). Use `DefaultGPT55` or `DefaultGPT56Luna` on the router, and a strong reasoning model on the planner.
   - Preserve the template's `SRA_*` context variables and system instructions (`service.sp_setup_basics.htm`).
   - Add your business subagents (e.g. product troubleshooting, policy lookup, claims/compliance grounding) and wire actions with full I/O declarations (`agentforce-toolkit/lessons/01-action-io-declarations.md`).
4. **Grounding choice:**
   - Use **native Agentforce Data Library / Knowledge grounding** for general SOP summarization.
   - Use a **custom Apex + Flex Prompt Template + Data 360 Retriever** action when you need deterministic verbatim verification (e.g. regulated approved claims or medical safety warnings), strict `NO_ANSWER` fail-closed behavior, or custom brand/audience SQL prefilters.
5. **Lightning Record Pages:** Place the **Agentforce Service Assistant** component (`runtime_service_plan:servicePlan`) on your Case, Messaging Session, and/or Voice Call FlexiPages and enable Dynamic Plans (`enableCaseDynamicPlan`, `enableVoiceDynamicPlan`) in Setup → Service Assistant.
6. **Verify in the real UI:** Always test in an actual Case / Voice Call Lightning record page (not only Agent Builder Preview or CLI preview), because standalone previews do not run the full Service Assistant plan-generation lifecycle or render panel citations.

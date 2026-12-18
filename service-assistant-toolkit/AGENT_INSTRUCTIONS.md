# Service Assistant — Instructions for AI Coding Agents

Read `README.md`, this file, `GOTCHAS.md`, and `references/salesforce-help.md` before designing,
editing, deploying, or troubleshooting an **Agentforce Service Assistant** (`ServicePlanner`) agent.

## 1. Confirm Scope and Surface First

- **Verify whether the user needs Service Assistant (`ServicePlanner`), an Employee Agent, or both.**
  - Service Assistant runs **only** in the embedded `runtime_service_plan:servicePlan` component on
    **Case**, **Messaging Session**, and **Voice Call** record pages. It cannot be opened from the
    top-right Agentforce header panel.
  - If reps also need an on-demand assistant from any page in the top-right Agentforce panel, build
    a companion **Employee Agent** sharing the same underlying Apex / Flow / Prompt Template actions.
- **Check Setup → Service Assistant configuration** before assuming an agent is live:
  - Default agent selected per channel (Case, Messaging, Voice).
  - Dynamic Plans toggle (`enableCaseDynamicPlan`, `enableVoiceDynamicPlan`) vs Guidance Plans.
  - Eligibility Flow active and wired for each channel.
  - For Voice / Messaging: confirm live transcription / `ConversationEntry` records actually arrive
    on real calls or sessions before debugging the agent.

## 2. Authoring Rules for `ServicePlanner` Agents (Agent Script / NGA)

- **Preserve template scaffolding (`service.sp_setup_basics.htm`):**
  - Keep the built-in `SRA_*` variables (`SRA_runtimeGroundingData`,
    `SRA_runtimeRelatedRecordContext`, `SRA_runtimeContextEntity`, `Adaptive_ConversationHistory`)
    and `currentRecordId`. Do not rename or remove them.
  - Keep the template router's classification logic when the agent has multiple business subagents.
    Only simplify router transitions intentionally when all turns belong to a single subagent, and
    document that tradeoff so future subagents restore classification cleanly.
- **Router model check (critical — Dec 2026):**
  - Inspect `start_agent agent_router` for `DefaultEinsteinHyperClassifier`. Agents upgraded from
    the legacy builder to Next-Gen Builder can inherit `DefaultEinsteinHyperClassifier`, which
    truncates router system prompts at ~1,400 characters and drops `SRA_runtimeGroundingData`
    (see `GOTCHAS.md` #1).
  - Switch `agent_router` to `DefaultGPT55` or `DefaultGPT56Luna` and verify multi-turn routing.
- **Subagent design:**
  - The Service Assistant template ships with no business subagents — you add them.
  - Avoid a catch-all `off_topic` subagent that aggressively intercepts short follow-up questions on
    a Case or Voice Call; on a record page, brief follow-ups ("what about charging?", "send the SOP")
    refer to the active Case context and should stay in the troubleshooting subagent.
- **Action design & running user identity:**
  - Remember that Service Assistant actions execute as the **ServicePlanner User**, not the human
    service rep (`service.sp_setup_basics.htm`).
  - **Never** rely solely on `UserInfo.getUserId()` to infer the rep's brand, market, or business
    unit. Resolve context from the **Case / VoiceCall / MessagingSession record** first (via
    `currentRecordId` or extracting the Case ID from `SRA_runtimeGroundingData`), and accept an
    explicit override parameter from the conversation.
  - Follow `agentforce-toolkit/lessons/01-action-io-declarations.md` for complete action I/O
    declarations and `agentforce-toolkit/lessons/05-publish-and-versioning.md` for `--skip-retrieve`
    publishing.

## 3. Grounding Strategy (Native vs Custom Apex)

- **Use native Agentforce Data Library / Knowledge grounding** when standard chunk summarization
  is sufficient and no character-for-character compliance check is required.
- **Use a custom Apex action wrapping Flex Prompt Templates + Data 360 Retrievers** when you need:
  - Deterministic post-generation verification (e.g. verbatim regulatory claims or medical safety
    warnings with fail-closed `NO_ANSWER`).
  - Custom SQL prefilters on brand, market, product, or audience (`INTERNAL` vs `PUBLIC`) before
    generation.
  - Relative in-org Lightning links (`/lightning/r/Knowledge__kav/<Id>/view`) and verified external
    document URLs (with `CspTrustedSite` Trusted URLs configured so links are not redacted).

## 4. Testing and Verification Rules

- **Do not rely on Builder Preview or CLI preview alone:**
  - Agent Builder Preview runs standalone without Service Assistant's full plan-generation reasoning.
  - CLI `sf agent preview start --authoring-bundle <NAME> --use-live-actions` is great for fast
    regression checks of action invocation, grounding, verbatim compliance, and `URL_Redacted`
    checks, but it does **not** render Service Assistant plan cards, citation chips, or rich text.
  - Always perform a final check on a real **Case / Voice Call / Messaging Session** Lightning page
    in the target org.
- **Observability & feedback:**
  - Do not promise Testing Center, Agent Analytics, Observability, or Session Tracing for Service
    Assistant until Salesforce adds support (`service.sp_performance.htm`, Dec 2026).
  - Use the **Service Insights** dashboard for Case plan ratings (`GenAIFeedback`), and note that
    step-level / chat / Voice thumbs up/down arrives natively with the ACC panel migration.

## 5. Conflicting Guidance

- **Router model (`DefaultEinsteinHyperClassifier` vs `DefaultGPT55` / `DefaultGPT56Luna`):**
  - *Superseded:* Leaving `DefaultEinsteinHyperClassifier` on `ServicePlanner`'s `agent_router`
    after migrating to Next-Gen Builder, or assuming `DefaultEinsteinHyperClassifier` is required to
    avoid safety false positives.
  - *Recommended (Dec 2026):* Use `DefaultGPT55` (the new-template default) or `DefaultGPT56Luna`
    on `agent_router`. `DefaultEinsteinHyperClassifier` truncates the >6,000-char Service Assistant
    router prompt at ~1,400 chars and ignores `SRA_runtimeGroundingData`. Re-check after release
    `264.17` when the router migration fix ships.
- **Modifying the router:**
  - *Official Help rule:* Do not modify the template's router, system instructions, or `SRA_*`
    variables (`service.sp_setup_basics.htm`).
  - *Practical exception (Dec 2026):* Swapping the router's `model_config` away from
    `DefaultEinsteinHyperClassifier` is required on migrated orgs until `264.17`. Keep the template
    router instructions intact whenever you have 2+ business subagents.
- **Custom Lightning Type (CLT) feedback cards in Service Assistant:**
  - *Superseded:* Building a custom CLT LWC card solely to add interim thumbs up/down inside
    Service Assistant chat/plan steps.
  - *Recommended (Dec 2026):* Rely on native Case Plan Summary feedback (`GenAIFeedback`),
    top-panel Employee Agent feedback (if deployed), and a lightweight Quick Action / Flow for
    knowledge-gap reporting until native step-level feedback ships with the ACC panel.

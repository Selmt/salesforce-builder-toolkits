# Service Assistant — Gotchas

Field-verified gotchas for **Agentforce Service Assistant** (`ServicePlanner`), dated with sources.
Findings older than ~3 months should be re-checked against current Salesforce Help and release notes.

---

### 1. `DefaultEinsteinHyperClassifier` truncates the Service Assistant router prompt (Dec 2026)
- **Symptom:** Service Assistant misroutes follow-up questions, ignores Case/Voice grounding context,
  or falls into an off-topic / fallback branch on migrated Next-Gen Builder agents.
- **Cause:** `DefaultEinsteinHyperClassifier` only reads the first ~1,400 characters of the router
  system prompt. The out-of-the-box Service Assistant router prompt is >6,000 characters, so the
  classifier silently drops reasoning instructions and `SRA_runtimeGroundingData`. New agents created
  from the template default to GPT-5.5 (`DefaultGPT55`); the "upgrade to new builder" migration path
  is what injects `DefaultEinsteinHyperClassifier` (fix targeted in `264.17`).
- **Fix:** Set `agent_router` to `DefaultGPT55` or `DefaultGPT56Luna` (and use a strong reasoning
  model such as GPT-5.6 or Claude Sonnet on the planner). Re-publish and test multi-turn follow-ups.

### 2. Actions execute as the ServicePlanner User, not the human service rep (Dec 2026)
- **Symptom:** Apex actions that call `UserInfo.getUserId()` to read the rep's brand, country,
  sales org, or profile return the technical **ServicePlanner User** record (often blank defaults)
  instead of the logged-in human rep.
- **Cause:** Service Assistant executes actions under its dedicated ServicePlanner agent user
  ([service.sp_setup_basics.htm](https://help.salesforce.com/s/articleView?id=service.sp_setup_basics.htm&language=en_US&type=5)).
- **Fix:** Resolve brand, market, and audience from the **Case / VoiceCall / MessagingSession**
  record first, and accept explicit parameters from the conversation. Use `UserInfo.getUserId()`
  only as a last-resort fallback.

### 3. Context variables split: `SRA_runtimeGroundingData` vs `SRA_runtimeRelatedRecordContext` vs `currentRecordId` (Dec 2026)
- **Symptom:** References like `@Case.Id` fail compilation in Agent Script; `currentRecordId` can
  be empty in some Case invocations; `SRA_runtimeRelatedRecordContext` is empty on Case pages.
- **Cause:** The legacy `SRA_runtimeContext` variable was split into:
  - `SRA_runtimeGroundingData` — Case fields, comments, emails, feed, or live Messaging/Voice
    transcripts (populated across channels).
  - `SRA_runtimeRelatedRecordContext` — Messaging and Voice only (empty on Case).
  - `SRA_runtimeContextEntity` and `Adaptive_ConversationHistory`.
- **Fix:** Preserve all `SRA_*` variables from the template. If `currentRecordId` is blank on a Case
  turn, extract the 15/18-character Case ID (`500...`) from `SRA_runtimeGroundingData` as a fallback
  in your Apex action or prompt input mapping.

### 4. Service Assistant cannot open in the top-right Agentforce header panel (Dec 2026)
- **Symptom:** Reps look for Service Assistant in the global top-right Agentforce icon and cannot
  select it.
- **Cause:** `ServicePlanner` is exclusively an embedded record-page assistant
  (`runtime_service_plan:servicePlan`) for Case, Messaging Session, and Voice Call.
- **Fix:** If reps need a global top-bar assistant, deploy a companion **Employee Agent** sharing
  the same Apex / Prompt Template / Data 360 Retriever stack.

### 5. `off_topic` subagents trap legitimate follow-up questions on Case pages (Dec 2026)
- **Symptom:** A rep asks a short follow-up on a Case ("what about the UK SOP?", "how long does it
  charge?") and gets routed to an `off_topic` refusal instead of the troubleshooting subagent.
- **Cause:** The Service Assistant template ships with no business subagents; adding a generic
  `off_topic` subagent copied from a standalone chatbot competes with short context-dependent rep
  follow-ups.
- **Fix:** Keep out-of-scope handling inside the business subagent's prompt/guardrails (with strict
  `NO_ANSWER` fallback) rather than a separate aggressive `off_topic` router target.

### 6. Clickable links in Dynamic Plans & Trusted URLs (`URL_Redacted`) (Dec 2026)
- **Symptom:** Action outputs containing URLs either render as non-clickable plain text in Dynamic
  Plans or get replaced with `URL_Redacted`.
- **Cause (two separate issues):**
  1. **Redaction:** External domains not listed in Setup → **Trusted URLs** (`CspTrustedSite`) or
     hardcoded org hostnames can be redacted by Agentforce output sanitization.
  2. **Non-clickable text:** Action output fields rendered as plain `Text` in the Lightning type
     (`LightningDesktopCopilot`) do not hyperlink URLs.
- **Fix:**
  1. Use **relative Lightning paths** (`/lightning/r/Knowledge__kav/<Id>/view`,
     `/lightning/cmp/runtime_cdp__dataHarmonizedModelObjRefRecordHome?...`) for in-org links, and
     deploy active `CspTrustedSite` records (`Context=All`, `connect-src=true`) for external
     document hosts (e.g. Azure Blob / public website).
  2. For custom action outputs rendered in Dynamic Plans, configure the output field as **Rich Text**
     in the Lightning type definition so links render as clickable anchors.

### 7. Testing Center, Agent Analytics, Observability, and Session Tracing are unsupported (Dec 2026)
- **Symptom:** Service Assistant does not appear in Testing Center, Agent Analytics, or standard
  Agentforce Observability dashboards; Agent Builder Preview behaves differently from Case pages.
- **Cause:** As of Dec 2026 (`264.14`), those tools are not supported for Service Assistant
  ([service.sp_performance.htm](https://help.salesforce.com/s/articleView?id=service.sp_performance.htm&language=en_US&type=5)),
  and Builder Preview runs standalone without Service Assistant's plan-generation lifecycle.
- **Fix:** Combine `sf agent preview start --authoring-bundle <NAME> --use-live-actions` (for fast
  action/grounding/compliance regression checks) with live testing on real **Case / Voice Call**
  record pages, and monitor Case plan ratings via the **Service Insights** dashboard.

### 8. Native step-level thumbs up/down feedback is not yet OOTB (Dec 2026)
- **Symptom:** Thumbs up/down appears on Case Plan Summaries (`GenAIFeedback`), but not on
  individual Dynamic Plan steps, follow-up chat turns, or Voice plans (which auto-start without a
  summary card).
- **Cause:** Step-level and chat-turn native feedback ships when Service Assistant moves to the
  **Agentforce Conversation Components (ACC)** panel (targeted Q1 2027).
- **Fix:** Use native Case Plan Summary feedback + top-panel Employee Agent feedback (if deployed) +
  a lightweight **Report Knowledge Gap** Quick Action / Screen Flow for SME triage rather than
  maintaining a fragile custom CLT feedback card inside Service Assistant.

### 9. Voice Service Assistant requires live `ConversationEntry` transcription (Dec 2026)
- **Symptom:** Voice Service Assistant shows "Service Assistant is listening" on simulated calls,
  but never triggers automatically on real telephony calls.
- **Cause:** The telephony / Contact Center channel is not writing live transcript rows to
  `ConversationEntry` for real `VoiceCall` records.
- **Fix:** Query `SELECT Id, VoiceCallId, Message FROM ConversationEntry WHERE VoiceCallId = '<ID>'`
  on a recent real call. If 0 rows are returned, the blocker is telephony transcription enablement,
  not the Service Assistant agent or Eligibility Flow.

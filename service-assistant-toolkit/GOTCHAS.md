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

### 6. Clickable links in Dynamic Plans & Chat — Trusted URLs & `?URL_Redacted` (Dec 2026)
- **Symptom:** Action outputs containing URLs either render as non-clickable plain text, fail to display
  citations when `citations_enabled: False`, or have their query strings replaced with `?URL_Redacted`
  (for example `/lightning/cmp/runtime_cdp__dataHarmonizedModelObjRefRecordHome?URL_Redacted`).
- **Cause (three separate issues):**
  1. **Redaction on external hosts or query strings:** External domains not listed in Setup →
     **Trusted URLs** (`CspTrustedSite`) can be redacted, and Agentforce output sanitization strips
     query strings (`?c__contentId=...`) on Lightning component URLs into `?URL_Redacted`.
  2. **Disabled citations or missing inline links:** When `citations_enabled: False` and an Apex action
     returns URLs only in `AiCopilot.GenAiCitationInput` (not in the answer text), the planner writes
     plain-text source names with no hyperlink.
  3. **Non-clickable text in custom action outputs:** Action output fields rendered as plain `Text` in
     the Lightning type (`LightningDesktopCopilot`) do not hyperlink URLs.
- **Fix:**
  1. Prefer **query-free** links: relative `/lightning/r/Knowledge__kav/<Id>/view` for Salesforce
     Knowledge and direct `https://...` document URLs (backed by active `CspTrustedSite` records with
     `Context=All` and `connect-src=true`) ahead of query-string granular-citation URLs.
  2. Enable `citations_enabled: True` in the `.agent` file **and** append a deduplicated Markdown
     `**Sources:**` list (`- [Title](https://example.com/doc.pdf)`) directly to the action's answer text, instructing the
     subagent to preserve those Markdown links verbatim.
  3. For custom action outputs rendered in Dynamic Plans, configure the output field as **Rich Text**
     in the Lightning type definition so links render as clickable anchors.
- **Update (own run in a sandbox, live agent preview, 2026-12-23):** a relative `/lightning/...` link was dropped from the
  native citations and shown as plain text. The same viewer link as a full `https://<my-domain>/lightning/cmp/...?c__contentId=...`
  URL came back clickable and was **not** redacted. So make links absolute (`URL.getOrgDomainUrl()`), and the harmonized
  viewer link can come before the original file link. This replaces "relative" and "query-free first" in Fix 1 for
  the org's own domain; keep Fix 1 for external hosts. Case-page rendering not checked separately.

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

### 10. Existing Case chat sessions stay pinned to the `BotVersion` that started them (Dec 2026)
- **Symptom:** After publishing and activating a new `ServicePlanner` version (e.g. removing a custom
  card or changing actions), testing on an existing Case still runs the previous agent version's
  actions and UI.
- **Cause:** Service Assistant persists the open chat/plan session per Case record and pins that
  session to the `BotVersion` that originally started it.
- **Fix:** Always test a newly activated `ServicePlanner` version on a **fresh Case** (or a Case
  with no prior Service Assistant chat session; check with the query in gotcha 13), and delete or archive old sandbox test Cases that
  are pinned to retired prototype versions to avoid confusion during UAT. Note: Apex-only changes
  behind an existing action take effect immediately without a new Case.

### 11. Hiding the Service Plan — Chat-only mode vs Skip Summary Plan (Dec 2026)
- **Symptom:** Teams want the embedded Service Assistant chat sidebar without a Service Plan card
  generating on every Case.
- **Fix (in Setup → Service Assistant):**
  1. **Chat-only mode:** Enable **Chat with Service Assistant** and disable Case Service Plan
     generation (or the Eligibility Flow) so no Service Plan ever generates.
  2. **Dynamic Plan + Skip Summary Plan:** Keep Dynamic Plans on and enable **Skip Summary Plan** so
     the Service Plan summary card never renders while dynamic resolution steps still auto-generate.

### 12. Case Catch-Up & Insights toggles and blank Account Summary / Analytics (Dec 2026)
- **Symptom:** The Case sidebar shows `"Account Summary not available."` or an empty `Analytics` /
  `Opening Health Score` card, or reps are unsure what `Engagement Summary` summarizes.
- **Cause:** **Case Catch-Up & Insights** in Setup → Service Assistant exposes four individual
  toggles: **Engagement Summary** (powered by Prompt Builder template `Summarize Case Engagement`
  reading Case fields, comments, emails, and feed), **Opening Sentiment**, **Account Summary**
  (powered by `Summarize Related Account` — blank whenever `Case.AccountId` is null), and
  **Analytics** (Opening Health Score).
- **Fix:** Toggle off **Account Summary** and **Analytics** individually (or turn off **Case
  Catch-Up & Insights**) in Setup → Service Assistant when test or production Cases do not populate
  those fields, or inspect/customize `Summarize Case Engagement` and `Summarize Related Account` in
  Prompt Builder.

### 13. Which agent handled a Case, and why there is no plan: `GenOpPlanRequest` (23 Dec 2026)
- **Symptom:** After choosing another agent in Setup → Service Assistant you cannot tell whether the switch took
  effect. The choice did not appear in the Setup Audit Trail and was not found in org metadata.
- **Fix:** Every plan attempt writes a `GenOpPlanRequest` record; a successful one also writes a `GenOpPlan`:
  `SELECT Name, ParentId, Status, Reason, ErrorCode, ErrorMessage, RequestSource, AgentId, CreatedDate FROM GenOpPlanRequest ORDER BY CreatedDate DESC LIMIT 10`
  - `AgentId` is the `BotDefinition` Id, so it names the agent that ran. `ParentId` is the Case or Voice Call.
  - Seen on failures: `TopicNotFound` ("No matching topic found within LLM Response") and `InsufficientData`.
  - `RequestSource` is `CASE` or `VOICE_CALL`.
- **Use it to pick a test Case:** an existing Case with no `GenOpPlanRequest` picked up the newly selected agent, so a
  new Case is not required. On Case, the child relationships are `Plans` and `PlanGenerationRequests`.

### 14. Activating an agent does not put it in front of reps (23 Dec 2026)
- **Cause:** Several `ServicePlanner` agents can be active at once. The channel uses the one selected per tab in
  Setup → Service Assistant.
- **Fix:** Activate, select it on the **Case** (then **Voice**) tab, confirm with gotcha 13, and only then deactivate
  the previous agent. For a pilot on a live page, set component visibility to
  `{!$Permission.StandardPermission.ServicePlannerUser}` equals `true`; other users do not see the component.

### 15. Creating the agent user fails on the customer's own automation (23 Dec 2026)
- **Symptom:** Insert of the agent user is refused by a validation rule (for example a mandatory Federation ID) or by
  a record-triggered flow that assigns human licences.
- **Fix:** Look for an SSO-exempt field or a bypass permission in the validation rule first. A flow that cannot be
  bypassed needs the owner's approval to pause; restore the same version straight away and check no other user was
  created or changed meanwhile. Long term, have the flow skip agent licences.

### 16. Service Assistant finds no documents after someone edits Search Manager (23 Dec 2026)
- **Cause and fix:** the retriever used the index owned by Search Manager. See
  `data360-contextengine-toolkit/GOTCHAS.md` → "Enterprise Knowledge and Search Manager", first row. After any Search
  Manager change, run one document question through `sf agent preview ... --use-live-actions`.

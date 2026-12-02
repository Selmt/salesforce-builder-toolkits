# Lessons from Agentforce builds

Short lessons from building Agentforce agents with Agent Script, mostly employee agents
(the Agentforce panel in Lightning Experience and the Salesforce Mobile App), plus a few service-agent
and Data 360 findings. Each one is something the official docs don't say, or say differently, and that
cost real time.

Every lesson has the same shape: the rule, why (the symptom or exact error text), how (a minimal
snippet with placeholders), and the month it was found. Where sources disagreed, the lesson has a
**Conflicting guidance** section that recommends one side, keeps the other, and says when it applies.

## Index

| # | Lesson | One-line rule |
|---|---|---|
| 01 | [Action inputs and outputs](01-action-io-declarations.md) | Declare every schema input and output, bind every input, pin RAG ids; partial declarations fail silently. |
| 02 | [Deterministic gates](02-deterministic-write-gates.md) | Unlock writes from action outputs, bind stored values, propose before writing (one-turn confirmation window), pick from a list deterministically, return "" not null; prefer the LLM router over the HyperClassifier. |
| 03 | [Employee page context](03-employee-page-context.md) | Page context is three external string variables; resolve any record to its account deterministically; use relative record links. |
| 04 | [Prompt template activation](04-prompt-template-activation.md) | Active = Published version + root `activeVersionIdentifier`, deployed at API 66.0+; add a new version for templates in use; `{!$RelatedList:...}` needs a `getRelatedList` data provider. |
| 05 | [Publishing and versioning](05-publish-and-versioning.md) | Keep `developer_name` and folder name fixed, publish with `--skip-retrieve`, verify the planner bundle, grant `agentAccesses`, delete via `AiAuthoringBundle`. |
| 06 | [Preview and testing](06-preview-and-testing.md) | Script preview on plugin-agent 2.0+, always `--use-live-actions`, read the trace, test as real users in the panel; automate preview evals with live figures; Grid-based Testing Center runs employee agents. |
| 07 | [Employee voice](07-employee-voice.md) | Mobile Agentforce Voice for employee agents needs the flat `modality voice` block; the input-bar mic is dictation. |
| 08 | [Data 360 grounding](08-data360-grounding.md) | Choose the answer surface deliberately, never expose raw `cdpSubmitChatMessage`, no connected `DataQnAAgent`, Data Q&A only as a gated fallback; write the semantic utterance with every dimension, the currency and "one total row". |
| 09 | [Custom Lightning types](09-custom-lightning-types.md) | Card as the only output, `filter_from_agent: True`, immutable schemas, class access; flag pattern for cards after a handoff (never `run` a card action); checklists for the employee panel and Enhanced Chat v2. |
| 10 | [Acting for another user](10-acting-for-another-user.md) | Use the target user's time zone and ownership; check field access for the running user. |
| 11 | [Misheard names in voice](11-misheard-names-in-voice.md) | Boost spoken names with `inbound_keywords` (max 100), resolve names deterministically in the action and ask when unsure; the pronunciation dictionary is ignored on the employee flat block. |
| 12 | [Visit recording](12-visit-recording.md) | Record visits with the In-Person Meeting Assistant / Post-Meeting Voice Notes (Conversation Insights); read `VideoCall` + `VideoCallTranscript` by Event; In-Person Meetings toggle is UI-only; users need Run Flows. |
| 13 | [CRM Analytics data](13-crm-analytics-data.md) | `crma-beta` MCP is open beta and runs as the user; Apex `ConnectApi.Wave.executeQuery` applies the dataset predicate without Flex Credits; check every predicate branch you rebuild in Data 360. |
| 14 | [Optimization dashboard access](14-optimization-dashboard-access.md) | Observe & Optimize dashboards need Access Agentforce Optimization + Data Cloud User + Tableau Next Limited Consumer, even for System Administrators. |
| 15 | [Service-agent messaging deployment](15-service-agent-messaging-deployment.md) | Clone the whole messaging route, read back Flow/channel activation, create the Embedded Service deployment in Setup, and bound Omni handoff waits. |
| 16 | [Reading real sessions](16-reading-real-sessions.md) | Query the session trace DMOs before guessing; "Log in as" sessions record nothing but the start; no agent participant = the default assistant. |
| 17 | [Territory scope](17-territory-scope.md) | "My territory" = assigned territories plus all descendants, whatever `RoleInTerritory2` says; test a user on a parent territory. |
| 18 | [accApi from a flow screen](18-accapi-from-flow-screen.md) | A FlowScreen LWC can open the panel and `execute(text, botId)` to a chosen agent; text only, desktop only; get the `0Xx` Id from `BotDefinition` in Flow; clear stored action output in `before_reasoning`. |
| 19 | [Agent analytics app model](19-agent-analytics-app-model.md) | How the analytics app computes error, success, adherence, toxicity, quality, outcome, duration and router-turn topics; its Escalated field never fires; agree the escalation definition first. Deflection counts engaged sessions only; deflection scores get rescored for the whole history (past numbers change overnight), with a query to detect it. |
| 20 | [AI Summary component](20-ai-summary-component.md) | `industries_common:generateSummaryWrapper` renders HTML from the template; "Ask Agentforce" sends the hidden "Continue from the preceding conversation"; check which page admins get. |
| 21 | [Prompt Builder Apex resources](21-prompt-builder-apex-resources.md) | One Apex resource per class per template, literal parameters, template-built inputs with a caller override, remove old versions before deleting a class; Grid prompt columns need `inputTemplate`. |
| 22 | [Inline citations for Flex Prompt Templates](22-inline-citations-flex-prompt-apex.md) | Wrap custom Flex Prompt Templates in an Apex `@InvocableMethod` (`citationMode = 'post_generation'`, returning `AiCopilot.GenAiCitationInput`) for native clickable inline citations in Agent Script; replace `PRE_SIGNING_NOT_SUPPORTED` with metadata URLs. |

## How these were checked

Each lesson comes from a working build, in most cases confirmed by a live preview, a panel test as a
real user, or a retrieved planner bundle. Where a lesson rests on a design that compiled but wasn't yet
tested on the target surface, it says so. Platform behaviour changes with releases, so treat the dates
as "true as of" and re-check against `../agent-script-docs/` after each docs update.

## Adding a lesson

Keep the shape above, one topic per file, numbered. Keep it client-neutral: no customer or project
names, org ids, record ids, usernames, emails, My Domain hosts, org aliases, `ragFeatureConfigId`
values, customer object or field names, or credentials. Use placeholders such as `Sales_Assistant`,
`<TemplateName>`, `<UnifiedIndividualDMO>`. See `../AGENT_INSTRUCTIONS.md`.

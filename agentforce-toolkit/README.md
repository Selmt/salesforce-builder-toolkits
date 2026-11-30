# Agentforce toolkit

Reference material for building Agentforce agents with Agent Script, shared across projects: the
official docs, plus lessons from real builds that the docs don't cover.

## Contents

| Path | What it is |
|---|---|
| `agent-script-docs/` | Official Salesforce Agent Script documentation (`AgentScriptDocs.zip`, last updated 8 Oct 2026), unzipped. |
| `agent-script-docs/AgentScriptDocs-2026-10-08.zip` | The original download, for sharing. |
| `lessons/` | Short lessons from Agentforce builds (mostly employee agents), each with the rule, the symptom, a snippet and the date found. Start at `lessons/README.md`. |
| `AGENT_INSTRUCTIONS.md` | How AI coding agents should use this toolkit, and how to contribute a lesson. |
| `update-agent-script-docs.sh` | Refreshes `agent-script-docs/` from Salesforce's weekly bundle. |
| `scripts/panel_chat_as_user.py` | Tests an employee agent in the real Agentforce panel as another user (Log in as), with the known panel traps handled. See lesson 06. |

Optionally symlink `agent-script-docs/agent-script` to a fixed path (for example
`~/.cursor/docs/agent-script`) so local-docs skills can find it from any project.

## Where to look

| Topic | File (under `agent-script-docs/`) |
|---|---|
| Overview and index | `agent-script/agent-script.md` |
| Blocks (`system`, `config`, `variables`, `language`, `modality`, connections) | `agent-script/ascript-blocks.md` |
| Execution model and flow between subagents | `agent-script/ascript-flow.md`, `agent-script/ascript-lang.md` |
| Model selection (`model_config`) | `agent-script/ascript-model.md` |
| Actions, inputs/outputs, `require_user_confirmation`, `filter_from_agent` | `agent-script/reference/ascript-ref-actions.md` |
| Variables (custom, linked, `visibility`) | `agent-script/reference/ascript-ref-variables.md`, `ascript-ref-variables-list.md` |
| System variables (`user_input`, `current_modality`, `current_connection`, `uploaded_files`) | `agent-script/reference/ascript-ref-variables-system.md` |
| Utils (`transition`, `setVariables`, `escalate`) | `agent-script/reference/ascript-ref-utils.md` |
| `ask for` (beta) | `agent-script/reference/ascript-ref-ask-for.md` |
| `before_reasoning` / `after_reasoning` | `agent-script/reference/ascript-ref-before-after-reasoning.md` |
| Patterns (filtering, action chaining, multi-turn, required flow, transitions, conditionals) | `agent-script/patterns/` |
| Voice (`modality voice`, TTS models and voice catalogues) | `agent-script/ascript-voice.md`, `ascript-voice-catalog*.md` |
| Full example agents (customer support, lead gather, multi-turn, RAG, custom Apex action) | `agent-examples/` |
| Deploying agent metadata (API v67 vs v68+, package.xml samples) | `deploy-metadata/` |

## Lessons from builds (non-obvious, checked against these docs)

The full lessons, with symptoms, snippets, dates and conflicting guidance, are in
[`lessons/`](lessons/README.md). The short version:

- **Declare every action input and output, and bind every input**
  ([01](lessons/01-action-io-declarations.md)). There is no platform pre-assignment fallback; partial
  declarations pass validation and fail at runtime. Bind RAG parameters from the `knowledge` block,
  never `...`. Keep descriptions under 1000 characters: publish fails, with exit code 0, above that.
- **Gate write actions on state the model can't set** ([02](lessons/02-deterministic-write-gates.md)).
  Set the flag from an action output (`set @variables.x = @outputs.y`) and use it in `available when`,
  never a boolean the model fills via `@utils.setVariables`. Bind stored values (a proposed plan, a
  person's name) with `with input = @variables.x`; slot-fill (`...`) only what the user decides.
  Propose, wait for confirmation, then write.
- **Employee-agent page context** ([03](lessons/03-employee-page-context.md)) (`currentRecordId`,
  `currentObjectApiName`, `currentPageType`) is declared as `mutable string = ""` with
  `visibility: "External"`. Linked sources exist only for messaging and voice sessions. Copy the
  record into your own variable with a deterministic `if … run … set`, resolving contacts,
  opportunities and cases to their account.
- **Prompt templates are active only with a Published version plus a root `activeVersionIdentifier`**
  ([04](lessons/04-prompt-template-activation.md)), deployed at API 66.0+. The publish error "action
  must specify at least one input / output" on a prompt action has two causes: undeclared action
  inputs/outputs (lesson 01) or an inactive template. Check both (2026-07-03).
- **Publish with `--skip-retrieve` and keep `bundle-meta.xml` free of `<target>`**
  ([05](lessons/05-publish-and-versioning.md)). Never rename `developer_name` (that forks the agent),
  verify the compiled planner bundle, and grant `agentAccesses` or users won't see the agent. An Agent
  Builder engineer confirmed the `<target>`-free bundle and publish-then-activate in the target org
  (2026-09-10).
- **Previewing a published employee agent from the CLI** ([06](lessons/06-preview-and-testing.md))
  (`sf agent preview start --api-name …`) fails with `Invalid user ID provided on start session`,
  because employee agents have no agent user. Use `sf agent preview start --authoring-bundle <name>
  --use-live-actions` (plugin-agent 2.0+), or the Agentforce panel. Without `--use-live-actions`,
  action results are simulated and look real. `--use-live-actions` doesn't pass `@variables`-linked
  bindings to Flow actions; use Builder Live preview for those (2026-08-09).
  Preview runs as the CLI user, so test as real users in the panel.
- **Voice for employee agents** ([07](lessons/07-employee-voice.md)): Agentforce Voice in the
  Salesforce Mobile App needs the flat (V1) `modality voice` block (`voice_id`, `outbound_speed`,
  `outbound_stability`, `outbound_similarity`). The microphone in the input bar is plain dictation and
  needs no configuration. Don't edit voice in Builder: it mixes formats and fails with "Cannot mix V1
  and V2 voice properties". The nested format in the docs applies to service and telephony agents.
  The employee-agent voice product team confirmed the flat block (2026-10-14); the org
  also needs `AFVoiceForAEAEnabled` through the pilot.
- **Data 360 answers** ([08](lessons/08-data360-grounding.md)): never point an action at the
  asynchronous `cdpSubmitChatMessage` (the agent invents answers), don't use a `connected_subagent` to
  `DataQnAAgent` (it times out), and keep Data Q&A as a fallback gated behind curated actions. Route
  "a number" and "a meaning" to different paths. A reasoning turn has a cumulative limit of about
  118 s, so limit slow calls (including `analyzeSemanticData`) per turn (2026-10-08).
- **Custom Lightning type cards** ([09](lessons/09-custom-lightning-types.md)): return the card next to
  a text output, with `is_displayable: True` and `filter_from_agent: True`. Schemas are immutable once
  an active version uses them. Only the first card per conversation rendered in the desktop panel
  (2026-09-02), so
  keep the text output complete.
- **Acting for another user** ([10](lessons/10-acting-for-another-user.md)): build datetimes in that
  user's `TimeZoneSidKey` and set them as owner. Check field access for the running user, because
  employee agents run as the logged-in user.
- **Optimization dashboard access** ([14](lessons/14-optimization-dashboard-access.md)): assign
  Access Agentforce Optimization (`AgentforceInteractionExplorer`), Data Cloud User
  (`GenieUserEnhancedSecurity`) and Tableau Next Limited Consumer (`TableauNextLimitedViewer`). System
  Administrators need them too; the usual missing piece is the Tableau Next licence (Help + field reports,
  Oct 2026).
- **Service-agent messaging deployment** ([15](lessons/15-service-agent-messaging-deployment.md)):
  isolate the full cloned route, verify deployed Flows and channels are active, create the Embedded
  Service deployment in Setup before retrieving its site/network metadata, and configure a finite
  Omni push timeout so unanswered human offers can reroute.
- **Starting an agent from a flow screen** ([18](lessons/18-accapi-from-flow-screen.md)):
  `lightning/accApi` `open()` + `execute(text, botId)` from a FlowScreen LWC opens the panel and
  messages the chosen agent; both resolve to `undefined`, text only, desktop only. Get the
  `BotDefinition` Id in Flow, and clear stored action output in `before_reasoning` so a second
  message isn't answered from the first one's records (Oct 2026).
- **Agent analytics app model** ([19](lessons/19-agent-analytics-app-model.md)): the app's error,
  success, adherence, toxicity and quality definitions, router-turn topics and durations; its
  Escalated field never fires, so agree an escalation definition ("went to a human" or "tried to
  escalate") before reporting it. Deflection counts engaged sessions only. The platform can rescore
  deflection for the whole history, which changes past dashboard numbers overnight; how to detect it
  (production, Nov 2026).

## Updating the docs

Download page: <https://developer.salesforce.com/docs/ai/agentforce/guide/ascript-download-documentation.html>

Salesforce republishes the bundle every Thursday evening (PST) at a fixed link:
<https://resources.docs.salesforce.com/rel1/doc/en-us/static/misc/AgentScriptDocs.zip>
(documented in `agent-script-docs/agent-script/ascript-download-documentation.md`).

```bash
./update-agent-script-docs.sh   # run from this folder
```

The script downloads the bundle, prints the "last updated" date and the files that changed, and
replaces `agent-script-docs/` only if something changed. A symlink to
`agent-script-docs/agent-script` keeps working. Commit afterwards, and skim `lessons/` for anything
the new docs now cover or contradict.

Last checked: 9 Oct 2026, bundle dated 8 Oct 2026.

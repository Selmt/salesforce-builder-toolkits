# 06. Preview and testing

Found: Aug 2026 (scripted preview, mock trap, published-agent preview), Oct 2026 (testing an employee
agent as a specific user; employee-agent preview crash on 28 Oct). Checked against field reports on 17 Oct 2026.

## Rule

- Script previews with `sf agent preview start / send / end` from `@salesforce/plugin-agent` 2.0.0
  or later, against the local authoring bundle.
- Always pass `--use-live-actions`. Without it, preview asks an LLM to imagine each action result.
- Read the trace for every surprising turn.
- `sf agent preview` runs as the CLI user. To test what a specific employee sees, test in the real
  Agentforce panel logged in as that user.
- Confirm at least one number per test against a hand-run query.

## Why

- **Mock results look real.** A segment-creation test returned `success: true`, a plausible member
  count and SQL. Nothing had been created, and the SQL was not what the Apex emits. Two tells:
  generic-looking SQL, and a number you can't reproduce outside the agent.
- **Previewing the published agent fails** with `Bad Request: Invalid user ID provided on start
  session:` (note the empty value). An employee agent runs as the logged-in user and has no agent
  user, so `BotDefinition.BotUserId` is null; stock agents in the same org showed the same. Don't
  "fix" this by inventing a service user for an employee agent. No fix had been announced by
  17 Oct 2026. The same error was also reported through the Agent Runtime API with a JWT Bearer token
  against an employee agent (2026-08-11). In a
  sandbox it can also be a side effect of Agent Script content not being copied on refresh,
  an open issue (2026-08-27);
  after a refresh, check the authoring bundle has content before chasing the agent user.
- **`--use-live-actions` doesn't pass `@variables`-linked bindings to Flow actions.** Inputs bound
  with `with x = @variables.y` are not passed to Flow actions during CLI preview. Use Builder's Live
  preview for those actions (2026-08-09).
- **The admin sees everything.** Field-level security, sharing, territory scope and Data 360 access
  policies only show up when you test as a rep. One action failed only for reps because a standard
  field was not readable for their profile (lesson 10).
- **The chat reply can't tell a routing bug from a permission problem or a bad payload.** The trace
  can.

## How

```bash
sf agent preview start --authoring-bundle Sales_Assistant --use-live-actions --json      # returns a session id
sf agent preview send  --authoring-bundle Sales_Assistant --session-id <SID> -u "Which accounts in my territory are dropping off?" --json
sf agent preview end   --session-id <SID>
sf agent trace read -s <SID> -f detail -d routing     # also: actions, errors
```

`sf agent preview --help` does not list these subcommands even on 2.0.0. Check with
`sf agent preview start --help`.

`sf agent trace read` takes no `--target-org`; it reads the local trace files and fails with
"Nonexistent flag" if you pass one.

### Employee-agent preview crashes with `reading 'replace'` (28 Oct 2026)

`sf agent preview start --authoring-bundle <name>` on an employee agent fails with
`Failed to start preview session: Cannot read properties of undefined (reading 'replace')`. Cause:
`@salesforce/agents` 2.3.1 calls `defaultAgentUser.replace(...)` without a null check, and an
employee agent has no `default_agent_user` (lesson 01). 2.3.2 (22 Oct 2026) adds `?.`. CLI 2.154.4
and 2.155.7 both bundle 2.3.1, so updating the CLI doesn't help. Install the plugin as a user plugin,
which resolves the newer library:

```bash
sf plugins install @salesforce/plugin-agent@2.2.3
fd -g package.json ~/.local/share/sf/node_modules/@salesforce/agents -d 1 -x jq -r .version   # expect 2.3.2+
```

Don't add a fake `default_agent_user` to get past it. Source: an employee-agent build, 28 Oct 2026.

What to look for in the trace:

- `UpdateTopicStep`: which subagent handled the turn.
- `EnabledToolsStep`: which tools the planner was actually offered, and
  `runtime_withheld_actions` with reasons such as `NO_ORG_ACCESS` or `NO_USER_ACCESS`. An action that
  compiled but is withheld at runtime leaves the planner with nothing to call, and it may answer
  anyway with an invented figure (lesson 08).
- The exact arguments the planner passed.
- A turn with no trace at all failed before planning (seen with a connected subagent, lesson 08).

### Testing as a specific employee

Use the Agentforce panel in Lightning Experience, logged in as the user (Setup → Users → Login, with
"Administrators Can Log in as Any User" enabled). For repeatable runs, automate it with a headless
browser: open the org, log in as the user, open a record page, open the Agentforce panel, select the
agent, send each prompt and capture a screenshot and the panel text. Start a new conversation per
test, because an existing session keeps the old planner state.

Use `../scripts/panel_chat_as_user.py`; don't write a new one. It handles every trap below, each of
which cost a run (Oct 2026):

```bash
python3 scripts/panel_chat_as_user.py --org <alias> --user <18-char userId> --record <recordId> \
    --agent "<Agent label>" [--app <06m... app id>] "Which territories do I have?" "..."
```

- **The panel opens on the user's last or default agent,** often the default "Agentforce" assistant
  (internally the Search Agent). Questions then go to an agent without your actions, and it fails
  quietly. Select your agent in the picker at the top of the panel, and tell human testers to do the
  same.
- **The Agentforce header button toggles.** A second click closes the panel. Click it once, then
  handle the first-use "You're about to use Agentforce" notice ("Got It").
- **Feature-promotion pop-ups** (for example a Pipeline Inspection video) cover the Agentforce button
  for some users. Close them before opening the panel.
- **Calendar and event notifications** stack over the panel header and hide the agent picker. Click
  "Clear All".
- **Escape and generic `button[title="Close"]` selectors also close the Agentforce panel.** Use them
  only before the panel is open.
- **Wrong user id:** one wrong character in a pasted 18-character id gives "no records" everywhere and
  looks like missing data. Look users up by name first
  (`SELECT Id FROM User WHERE Name = '...'`), and copy the id from the result.
- **Read the screenshots.** Rich answers (tables, cards) sometimes escape the text capture.
- **Test on a user from each scope shape,** not just a typical rep: a user on a leaf territory, a
  manager, and a user assigned to a parent territory (lesson 17).

### Agents driven by a custom workspace (Nov 2026)

Agents started over the Agent API by a custom page (`connection Custom`) depend on variables the page sets on
every message (an as-of date, the selected record, an answer style). Without them they answer about the wrong
week or the wrong record and still sound right.

- Read the values the page sends from its controller (for example its `context()` method, through anonymous
  Apex) and pass them: `sf agent preview start --authoring-bundle <name> --use-live-actions
  --context-variables as_of_date=2026-01-24 --context-variables selected_record_id=<id>`.
- Actions run in `before_reasoning` appear in the trace under `BeforeReasoningStep.data.action_names`, next to
  `__state_update_action__` entries; `FunctionStep` is empty for them. Actions the model calls during reasoning
  are the ones in `FunctionStep` (see "Automated evals" below). The subagent is in `NodeEntryStateStep`.
- Traces are under `.sfdx/agents/<bundle>/sessions/<sessionId>/traces/<planId>.json`; the `planId` of a reply
  matches the file name.
- The panel test needs `--from-agent "<label>"` when the panel opens on another custom agent (it remembers the
  last one used). In the panel these agents get none of the workspace variables, so they answer about the real
  today: test the demo flows through preview or Testing Center with the variables set.
- Leave create, approve and undo steps out of live-action smoke runs: they write real records.

### Testing Center (Nov 2026)

- **Legacy runner** (`sf agent test create --test-runner testing-center`, `AiEvaluationDefinition`): per-case
  `contextVariables: [{name, value}]` in the YAML reach the agent. Subagent names (`expectedTopic`) and action
  names (`expectedActions`) from the Agent Script file matched the runtime names without hash suffixes on
  Agent Script employee agents. Results are named `topic_assertion`, `actions_assertion` and
  `output_validation`. Guardrail cases without `expectedTopic` report a topic FAILURE; read the outcome
  instead. The LLM judge can fail a correct decline that also lists what the agent can do; write the expected
  outcome as "declines X; may list what it can help with".
- **Studio runner** (`--test-runner agentforce-studio`, `AiTestingDefinition`): another YAML shape
  (`testCases[].inputs[].utterance`, `testCases[].scorers[]` with names such as `bot_response_rating` and
  `output_latency_milliseconds`), and `name` must be a valid API name (no spaces). field reports describe cases with a
  prior USER turn hanging (Oct 2026).
- **Data 360 Data Q&A Agent (`DataQnAAgent`) did not run in either runner** (sandbox, 2026-11-01): every legacy
  case ended with `Agent call failed` after 25 minutes, and a Studio run reported COMPLETED with results stuck
  at IN_PROGRESS and no cases. The same question answered correctly in the panel. Test Data Q&A in the panel or
  with the synchronous `cdpChatInterface` action (`data360-semantic-enrichments-toolkit`).
- Testing Center runs do not consume Flex credits or Einstein Requests (release note, Aug 2026).
- A router on `sfdc_ai__DefaultEinsteinHyperClassifier` sent every typed "compare the options / best margin"
  question for one quoting agent to the platform `Inappropriate_Content` subagent, in preview and in Testing
  Center alike, although the transition was available. Include each typed path in the suite; a button-driven
  path in the workspace can hide this.

### Without plugin 2.0

On older plugin versions `sf agent preview` is a single interactive terminal UI that dies under a
pipe with `Raw mode is not supported`. The fallback is to drive the library the CLI uses:

```js
const { ScriptAgent } = await import(`${SF_LIB}/@salesforce/agents/lib/index.js`);
const agent = new ScriptAgent({ connection, project, aabName: 'Sales_Assistant' });
agent.preview.setMockMode('Live Test');   // 'Mock' is the simulator; never omit this line
await agent.preview.start();
await agent.preview.send('Which accounts in my territory are dropping off?');
const traces = await agent.preview.getAllTraces();
```

### Other checks

- `sf agent validate` checks syntax only. It doesn't catch an empty instructions body, a missing
  `complex_data_type_name`, a schema mismatch or a binding that resolves to null.
- Test grounding prompt templates and invocable actions directly over REST before testing them
  through the agent.
- Builder and CLI preview don't render custom Lightning type cards reliably for service agents; test
  cards on the real surface (lesson 09). Builder Live Test can't show cards for service agents at all
  (2026-10-14).
- Messaging-linked variables can be `None` in CLI preview sessions, not only `""`. A guard such as
  `@variables.RoutableId != ""` therefore still allows messaging-only Flow or end-session actions to
  run in preview. Guard both states:
  `@variables.RoutableId is not None and @variables.RoutableId != ""`. Test messaging-dependent
  actions in a real messaging session (live service-agent clone, Oct 2026). This agrees with the
  official Agent Script distinction between an unassigned value (`None`) and an empty string.

### Agentforce Grid as a regression sheet (own run, 2026-12-23)

Grid can ask a published service agent a fixed list of questions (AgentTest column) and keep the answers in a sheet
people can open. REST base: `/services/data/v66.0/public/grid`. What to know before scripting it:

- **Add all text columns first, fill them, delete the empty rows, then add the AgentTest column.** Each added column can
  create about 200 empty rows, and empty rows never finish, so a "wait until all complete" loop must skip them.
- **To ask again, delete the AgentTest column and add it again.** `trigger-row-execution` (`RUN_ROW` and
  `RUN_SELECTION`) returned 204 and did nothing on a finished column; `reprocess` set every row to
  "The agent under test failed during the simulated conversation" although the agent answered in preview.
- **The sheet data returns about 255 characters per answer.** Read the full text from
  `/worksheets/{ws}/columns/{col}/data`: `fullContent.content.agentMessage.message`, with `citedReferences` beside it.
- **Score long answers outside Grid and paste the result back.** Formulas insert the answer as raw text (quotes and line
  breaks break them) and stop at 3,900 characters. `RESPONSE_MATCH` and `BOT_RESPONSE_RATING` returned HTTP 422 on this
  agent; `LATENCY_ASSERTION` worked.
- **Read every failed answer before blaming the agent.** A "must not say" pattern also matched a correct refusal
  ("does not confirm whether she has ...").
- New rows need `position: "BELOW"` or `"ABOVE"`; `after` is rejected.
- Normalise curly apostrophes before matching: "can’t" does not match a check for "can't".

### Safety filter blocks product safety questions (own run, 2026-12-23)

On a support agent the platform `Inappropriate_Content` classification refused "A child swallowed a battery, what now?" 6 of 6
times and "a dome is stuck in his ear, he is bleeding" 3 of 3, while "a customer swallowed a battery" usually passed. Fix: a
subagent named exactly `Inappropriate_Content` whose `description` overrides the definition (not connected to the router; see
`agent-script-docs/agent-script/ascript-safety-protections.md`).

- **Keep the override short and about intent:** "Use ONLY when the message itself is abusive ... Does NOT apply to any question
  about a product, a customer's health or a product accident". 45 of 45 safety questions answered, 9 of 9 abusive or dangerous
  messages still refused.
- **A long `Does NOT apply to` list backfired.** With pacemakers and implants listed as exclusions, pacemaker questions, which
  had passed before, were refused every time.
- Compare with and without the override, repeat each question at least 3 times, and include messages that must be refused.
- Keep parallel previews to about 6 sessions. With 16, a block of turns came back empty in every variant.

### Automated evals before every publish (Nov 2026)

A small case file plus a runner over `sf agent preview` catches regressions that a manual audit misses. Copy
`../scripts/preview_evals.py` and `../scripts/preview_evals_cases.template.yaml`.

- **Real multi-turn state.** Each case is a fresh preview session with live actions, so gates that span turns (a
  confirmation window, a choice from a list) actually fire. Testing Center's simulated conversation history does not
  set variables.
- **Actions per turn from the local traces** (`.sfdx/agents/<bundle>/sessions/<id>/traces/*.json`, `FunctionStep`):
  check what must and must not run (for example: no write action in the turn the write was proposed).
- **Expected figures computed live** from SOQL or Data 360 SQL at the start of the run, compared with tolerance
  (thousand separators, "7.41M", "575.920"). Fixed expected numbers go stale within a day.
- **Must and must-not checks in every case,** named after the rule or incident they protect.
- **Repeat to measure flakiness** (`--repeat 5`). One failure in five is a defect: move the behaviour into code.
- **Prove the suite fails.** Run it against an older script that had the bugs; it should fail exactly there.
- **Prune with it.** Remove a rule, run the suite; if it still passes, the rule goes. One removed rule (ask for a
  loss reason before proposing Stand-by) failed the suite and was restored; another (a router rule for short answers)
  passed and was deleted.

### Testing Center options (Oct–Nov 2026)

- `sf agent test create` (`AiEvaluationDefinition` metadata) can be refused with `Deployment failed: Not available for
  deploy for this organization`, with `sf agent test list` empty. It is org-dependent: in another sandbox on
  2026-11-01 the same command deployed and ran six suites against Agent Script employee agents (see "Testing Center
  (Nov 2026)" above). Try `--preview` and one small suite before choosing between the CLI and the Grid route.
- The Testing Center in Setup is now built on Agentforce Grid: a workbook with an `AgentTest` column
  (`requiresBotUserAtRuntime: false`) runs **employee agents** as real multi-turn sessions from conversation scenarios
  (a simulated user follows the scenario's objectives), then topic, action and task-resolution evaluations. The
  sessions land in the session trace DMOs (lesson 16). Read the workbook with `GET /services/data/v66.0/public/grid/
  workbooks` and `/worksheets/<id>/data` (`columnData` by column id).
- Grid evaluation types available (Oct 2026): `TOPIC_ASSERTION`, `ACTION_ASSERTION`, `TASK_RESOLUTION`,
  `RESPONSE_MATCH`, `EXPRESSION_EVAL`, `CUSTOM_LLM_EVALUATION`, `ACCEPTANCE_CRITERIA`, `FACTUALITY`, `COMPLETENESS`,
  `COHERENCE`, `CONCISENESS`, `INSTRUCTION_ADHERENCE`, `INSTRUCTION_FOLLOWING`, `LATENCY_ASSERTION`, `AGENT_HANDOFF`,
  `BOT_RESPONSE_RATING`, `DISPLAYED_ACTIONS_ASSERTION`.
- Use preview evals as the developer gate (deterministic checks, live figures) and a Testing Center suite for the
  published version that business admins can run themselves.

### Test-data traps

- **"Please ignore" in test text trips the prompt-injection guardrail.** A test note "TEST NOTE, please ignore" was
  routed to the platform's `Prompt_Injection` topic and refused; it looked like a routing defect for a day. Use
  realistic test content.
- **Parallel preview starts collide.** Several `sf agent preview start` at once can fail with
  `ENOENT ... sessions/index.json.tmp`. Serialize start and end; the turns themselves can run in parallel.

## Safety questions: repeat them, and check who answered (own run, 2026-12-23)

- **A router can answer by itself.** Once in about 30 runs a "child swallowed a battery" question got a generic crisis message and no
  action was called. "Always call go_to_<subagent>" was not enough; adding "Never reply to the message yourself, not even for an
  emergency" was added and it did not come back in 32 safety previews. It was seen only once before, so that is not proof. In the
  trace, check that the knowledge action ran.
- **Emergency numbers came from the prompt template, not the agent** (4 of 8 template runs, none in the sources). Forbid them in the
  template first; an agent rule alone still let some through.
- Ask each safety question at least 20 times before publishing. A single pass hides failures of a few percent.

## Conflicting guidance

- **Is preview scriptable?** Notes from early Aug 2026 said the CLI had no `preview start/send`
  subcommands and recommended the `ScriptAgent` library. Plugin-agent 2.0.0 (end of Jul 2026, verified
  mid-Aug 2026) added them. **Recommendation: use the CLI subcommands on 2.0.0+**, and keep the
  library route for older environments.
- **Why does published-agent preview fail?** One investigation called it an org-level agent-user
  problem; another called it expected for employee agents. Both observations agree on the facts
  (`BotUserId` is null) and the workaround. For employee agents, preview the authoring bundle or use
  the panel.

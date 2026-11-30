# 08. Answering data questions from Data 360

Found: Aug 2026 (three Data 360 agents: semantic model, Data Q&A, segments), Oct 2026 (employee sales
agent with curated Apex analyses and Data Q&A as fallback). Checked against field reports on 17 Oct 2026.

## Rule

1. Pick the answer surface by what the org actually has (table below), and check entitlement first.
2. Never point an agent action straight at `cdpSubmitChatMessage`.
3. Don't delegate to the stock `DataQnAAgent` through `connected_subagent`.
4. When the agent has curated actions, Data Q&A is a strict fallback that runs only after a curated
   action has run and couldn't answer.
5. Route "a number" and "a meaning" to different paths, and forbid the knowledge path from quoting
   figures.
6. Remember who the query runs as: employee agents run as the logged-in user, in CRM and in Data 360.
7. Budget the whole turn, not each action. A reasoning turn has a cumulative limit of about
   118 seconds across all its steps (2026-10-08).
   Limit slow calls, including `analyzeSemanticData`, to one or two per turn.

## Answer surfaces

| Situation | Use | Notes |
|---|---|---|
| A curated semantic model exists and `analyzeSemanticData` is in the org's standard actions | `standardInvocableAction://analyzeSemanticData` | Governed metrics, best quality, about 20 s. Pin `targetEntityId` and `targetEntityType`. The model needs `agentEnabled = true`. Several calls in one turn can hit the ~118 s turn limit (rule 7). |
| Tableau Next is enabled and a semantic model exists, and you want the full Tableau Next agent (charts, model discovery) | A `connected_subagent` to the org's Tableau Next agent, target `agentforce://X<15-char org id>_Tableau_Next_Agent` | Worked (customer production org, Oct 2026) but slower (60-130 s) and it picks the model itself. Prefer `analyzeSemanticData` pinned to the model (first row) for governed answers; it was usable although `GET /actions/standard` did not list it: try publishing before ruling it out. |
| A semantic model exists but `analyzeSemanticData` is not entitled | `d360_sdm_query` through the Data 360 MCP execute action | Same model and numbers. Give the planner complete payload templates. |
| No semantic model; open questions over DMOs | Autolaunched Flow calling `cdpChatInterface`, targeted as `flow://<Flow>` | Synchronous Data Q&A: returns `response`, `generatedSql`, `queryData`, `queryInfo`, `tables`, `chatuuid`. 20–60 s. |
| Curated Apex analyses plus an open-question fallback | Apex invocable that calls the Data Q&A standard action, submits, then polls `submittedUuid` within a time budget and returns a `pendingRequestId` when not done | Lets you pin rules (`customInstruction`) and the user's scope (`additionalContext`). The agent calls again with `pendingRequestId` up to twice before telling the user to ask again. |
| The agent must write its own SQL (segments, profiling) | Data 360 MCP meta-tools (`search` → `payload_examples` → `execute`) | Needs a data dictionary for grounding; see the `sf-ai-agentforce-data360` skill's references for the full pattern. |

Check entitlement before designing around an action: `GET /services/data/vXX.0/actions/standard`.
`analyzeSemanticData` was present in some orgs and absent in others, even where the Data 360 API
happily built and queried a semantic model.

## Why

- **`cdpSubmitChatMessage` is asynchronous.** It returns only `submittedUuid`, `status` and
  `dataSpaceName`. A normal planner gets an acknowledgement, has nothing to report, and invents SQL
  and figures that look like a working feature. The stock Data Q&A agent works only because it uses a
  dedicated planner that polls. Agent Script can't poll, but Apex can.
- **`cdpChatInterface` can't be targeted directly.** Publish fails with `Source action's invocation
  target does not match invocation target from action definition. To fix, update the 'target'
  attribute value from standardInvocableAction://cdpChatInterface to
  standardInvocableAction://cdpSubmitChatMessage.` Wrap it in a Flow instead. The Flow ported between
  orgs unchanged.
- **A connected `DataQnAAgent` never answered.** Every question returned `Unfortunately a system error
  occurred`, after about 124 s in supervision and handoff mode alike, or after about 60 s with no trace
  at all. In one build the `connected_subagent` survived in the stored authoring bundle but was absent
  from the compiled planner bundle, with no error at validate or publish. The Flow route answered the
  same questions in 36–58 s.
- **An Apex REST callout with the user's session fails inside an agent turn.** `UserInfo.getSessionId()` in an Apex action called by an employee agent gave `401 INVALID_SESSION_ID` from the org's own `/semantic-engine/gateway`, although the same code worked from anonymous Apex (customer production org, Oct 2026). Don't build an action on a self-callout with the session; use the connected Tableau Next agent, or a named credential that acts as the user.
- **A withheld action produces a confident lie.** An action that compiled but was withheld at runtime
  (`runtime_withheld_actions` with `NO_ORG_ACCESS` or `NO_USER_ACCESS` in the trace) left the planner
  with no tool, and it answered "based on the governed semantic model" with an invented number. Tell
  the agent that measure names in its prompt are a menu of things it may request, not data, and that
  no figure may be stated unless a tool returned it this turn.
- **Two answer paths over the same data contradict each other.** An open Data Q&A path ranked regions
  by a sum where the governed model ranked by average, and gave a different leader. Router rules to
  keep them apart kept leaking. Keep a second path only for questions the curated path can't reach.
- **The turn limit is cumulative, and `analyzeSemanticData` isn't immune.** The whole reasoning turn
  has a limit of about 118 seconds; slow steps, `AnalyzeSemanticData` among them, add up and hit it.
  The real fix is long-running action support, which was a pilot and not GA (2026-10-08).
  In another report six `AnalyzeSemanticData` calls in one turn hit the two-minute cap (
  2026-09-23).
  The ~124 s failures of a connected `DataQnAAgent` above are consistent with the same cap.
- **Data Q&A answers can arrive after the turn ends.** When an Agent Script employee agent calls the
  Data Q&A action, the answer can come back after the turn has already ended. An earlier fix,
  an open issue, covered only the ReAct planner (2026-09-02). This is
  another reason to wrap Data Q&A in a Flow or an Apex poller instead of calling it straight from the
  script.
- **A document library answers number questions if you let it.** Training material contains worked
  examples and screenshots with real figures, so retrieval always finds something, and it arrives with
  a citation.

## How

### Data Q&A as a strict fallback

Gate the hand-over on the curated action's result, and list what the curated action can't answer so
the model doesn't pass off partial figures:

```yaml
subagent sales_analysis:
    reasoning:
        instructions: ->
            | Always call {!@actions.analyse_sales} first. Only when its result can't answer the question (it says it cannot, has no data, or the question needs a measure, filter or combination the result doesn't contain), hand over with {!@actions.go_to_data_question}, without writing a reply first.
            | {!@actions.analyse_sales} does NOT answer: counts of accounts by an attribute, exclusions across brands ("bought X but never Y"), conditions on visits, cases or opportunities. Never present its figures as the answer to such a question.
        actions:
            analyse_sales: @actions.analyse_sales
                with question = ...
                set @variables.sales_result = @outputs.resultText
            go_to_data_question: @utils.transition to @subagent.data_question
                available when @variables.sales_result != ""
```

Don't route to the fallback from the start router, and don't let the fallback transition back into
the curated analyses. Label fallback answers as coming from a generated query, so they read as
indicative rather than governed.

### Make Data Q&A pick the right table

Data Q&A's arithmetic was correct every time; the risk was choosing the wrong table (a source DMO or
a data graph table instead of the unified one), which gives a plausible, slightly wrong number with no
warning. Pin the canonical entity in `additionalContext` (or `customInstruction` from Apex):

```
Use <UnifiedIndividualDMO> as the canonical individual entity. Do not use <SourceIndividualDMO> or any data graph table for counts of individuals.
```

Data Q&A weighs the utterance above `customInstruction`, so repeat the rules it keeps breaking (for
example "use COUNT(DISTINCT …) for how many") as a short suffix on the utterance. Forward the **most
recent** `chatuuid` for follow-ups; it changes on every answer. Refuse "which data model objects
exist" questions; answers were incomplete and varied by tenant.

### Number versus meaning

- Route on one axis: does the user want a number or a meaning? A place, team or account name next to
  "numbers", "figures", "score", "performance" or "doing" goes to the data path even when documents on
  the subject exist. Name the shorthand users really type.
- Tell the knowledge subagent never to repeat a figure from a passage, caption or image, and why
  (illustrative, out of date). If a number question reaches it anyway, it should say the figure comes
  from the data path and offer to get it.
- Every time you widen the knowledge subagent's scope, sharpen what still belongs to the data path.

### Knowledge library checks

A library can report every stage as succeeded and still return nothing. In one case the "PDFs" were
presentation files with a `.pdf` extension and produced zero chunks. Check chunk and vector row counts,
and test retrieval with `vector_search()` before blaming the agent.

### Who the query runs as

- Employee agents have no agent user. Actions run as the employee, so CRM object, field and record
  access apply automatically.
- Data 360 has its own row-level access. Until Data Governance policies exist, the default allow-all
  policy lets every Data 360 user see every row, so "my accounts" in a Data 360 query is only scoped if
  you scope it. Pass the user's territory or ownership explicitly (for example in `additionalContext`)
  until policies are in place.
- Changing Data 360 access policies changes the agent's Data 360 answers for every user at once,
  because those queries run as the user. Test as each persona afterwards.
- Service agents run as their agent user; when called headlessly through the Agent API, `bypassUser`
  decides whether access is evaluated as the token's user or the agent user.

### Writing the analyzeSemanticData utterance (Oct–Nov 2026)

The agent writes the question the semantic layer answers, so most wrong answers start in that utterance.

- **List every dimension the model has** in the instructions. A dimension missing from the list (a DSO group) made the
  agent write "by Account Name", and rankings came back per account; the semantic layer's business preferences
  corrected it in some runs only.
- **Say the measure and the currency.** For "net sales" in one country the layer sometimes used the CHF measure and
  said CHF. Write "Net Sales in local currency" for one country, keep a CHF label when the answer gives one (only
  replace a placeholder "$"), and add the rule to the business preferences. A rule that relabelled every answer to
  the local currency turned correct CHF figures into wrong pound figures.
- **Ask for one total row** ("total Units and total Net Sales ..., one total row, not by customer") when the user wants
  a total; otherwise the layer may group by customer and the totals never appear.
- **Fix the period in the utterance** ("for 2026"); identical utterances still gave different 2026 totals until the
  measure was pinned, so check figures against SQL in the evals (lesson 06).
- **Growth and decline need change measures in the model** (Nov 2026). Asked to compare two periods, the layer got
  signs and baselines wrong; with calculated "last 3 months", "previous 3 months" and "change" measures the answers
  matched SQL (semantic layer toolkit, `runbook/ai-readiness.md` section 6). In the agent, use them for growth,
  decline and change questions only, ask for them without a period, and keep words like "no date filter" out of
  example utterances: example wording leaks into other questions.
- **Rank by name and id** ("by Account Name and Account Id ... never show the Id") when display names repeat.
- **Read the query the layer built, not only the answer.** The action output in the session trace step
  (`ssot__AiAgentInteractionStep__dlm.ssot__OutputValueText__c`) holds `structuredSemanticQuery` with the fields,
  groupings and filters; it showed every cause above (an added month grouping, a sales-line filter on a case count,
  an owner filter instead of territories). Lesson 16 has the queries.
- **Repeat each question.** Single runs passed while repeats of the same question failed one time in three; run the
  trend and ranking cases at least three times after every rule change. Some failures were platform errors of the
  action ("Action timed out", "Invalid response from Core Action Execution"): the turn ends with the agent's generic
  error message and can't be retried inside that turn.

### An employee analyst on one semantic model (Nov 2026)

Built in a production org on a CRM sales and service model, as a copy of an existing `analyzeSemanticData` analyst
with charts (`visualizationMetadata`) and sources (`answerArtifacts`) displayable.

- **Look up `source` first** (Conflicting guidance, last item), and set `agentEnabled: true` plus
  `businessPreferences` on the model before the first test (semantic layer toolkit, `runbook/ai-readiness.md`).
- **German questions got English answers** until `language.additional_locales: "de,fr,it"` was set, although the
  instructions said "answer in the user's language". The action returns English text; the instructions also say
  to translate it and keep figures and names unchanged. This is not only a voice setting (lesson 07).
- **The CLI preview shows text only.** `sf agent preview send --authoring-bundle <name> --use-live-actions` returns
  the agent's reply with `result: []`: no chart and no `answerArtifacts`. Check charts in the Agentforce panel.
  The first `preview start` once returned JSON without `result` (no session id); the retry worked.
- **The standard analytics agents already exist.** Enabling Agentforce with Tableau Next created "Semantic Modeling"
  (`AnalyticsAgentAutoSDM`, template `Analytics__SemanticModelerAgent`) and "Analytics and Visualization V2"
  (`AnalyticsAgentConcierge`, template `Analytics__WaiiAnalyticsAgent`), both active, with access permission sets
  `AgentAccessAutoSDM` and `AgentAccessConcierge`. Check `BotDefinition` before creating them from a template. Users
  open Analytics and Visualization from the Agentforce icon on a Tableau Next dashboard or metric details page and
  pick it from the agent list.

## Conflicting guidance

- **Flow-wrapped `cdpChatInterface` or an Apex polling wrapper?** The Aug 2026 guidance said Agent
  Script can't poll, so use the synchronous `cdpChatInterface` in a Flow. In Oct 2026 an employee
  agent called the Data Q&A standard action from Apex, submitting and polling inside the action, which
  also works and lets you add rules and user scope in code. **Recommendation:** the Flow when you want
  no code and the answer comes back within a turn; the Apex wrapper when you need pinned rules, user
  scoping or a "still working, ask again" path. Never expose the async submit action to the planner
  directly.
- **Keep an open-question path at all?** The Aug 2026 semantic-model agent removed its Data Q&A path
  because it contradicted the governed model. The Oct 2026 agent kept one as a strict fallback behind
  curated actions. Both hold: drop the open path when a governed model covers the domain; keep it, gated
  as above, when curated actions leave real gaps.

- **Connect a stock agent as a subagent?** Rule 3 says don't connect the stock `DataQnAAgent`: it never answered (Aug 2026). In Oct 2026 a connected **Tableau Next agent** answered correctly in production. **Recommendation:** use `analyzeSemanticData` pinned to the model (`targetEntityId` = model record id, `targetEntityType` = `sdm`, `source` = the org's `AnalyzeSemanticData` function, see the next item), as in the marketing-data agent of a cosmetics org; connect the Tableau Next agent only when charts or model discovery are wanted; keep Data Q&A behind an Apex or Flow wrapper as the fallback.
- **`source` of the `analyzeSemanticData` action.** The item above used to say `source = Analytics__AnalyzeSemanticData`. In two production orgs (Nov 2026: a retail org and a consumer-goods manufacturer) the function was org-specific, `AnalyzeSemanticData_<15-char id>`, and that name published fine. **Current:** look it up before writing the bundle: `SELECT DeveloperName FROM GenAiFunctionDefinition WHERE DeveloperName LIKE '%Semantic%'` (it lists `AnalyzeSemanticData_<id>` "Analyze Data" next to `CreateSemanticDataModel_<id>`); use `Analytics__AnalyzeSemanticData` only where that query returns it.

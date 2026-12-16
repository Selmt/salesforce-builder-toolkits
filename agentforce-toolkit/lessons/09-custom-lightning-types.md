# 09. Custom Lightning types: rendered cards

Found: Aug 2026 (service agent in Enhanced Chat v2, verified live), Oct 2026 (employee agent cards for
the Lightning Experience panel, designed and compiled; earlier employee agents used the same pattern
in production), 5 Nov 2026 (employee agent panel, three-card overview verified live after a long
diagnosis; see "Employee panel: card shows as text or as an error"), 16 Nov 2026 (cards after a
button handoff, flag pattern, verified live), 16 Dec 2026 (Coworker delegated sub-agent CLT
passthrough verified live; single-topic `topic_selector` Turn 2 refusal diagnosed from session
traces). Checked against field reports on 17 Oct 2026, 5 Nov 2026 and 16 Dec 2026.

## Rule

- Make the card the action's only output when the card is the answer. Mark it
  `is_displayable: True` and `filter_from_agent: True`. A text output next to it made the planner
  answer in prose and skip the card (5 Nov 2026, employee panel); see Conflicting guidance.
- Every Apex class in the invocable output is top-level and `global`, including the result wrapper
  the `@InvocableMethod` returns. An inner `Result` class gave "There was a problem rendering."
- Type the card output as `object` with `complex_data_type_name: "c__<TypeName>"`, matching the
  `lightningTypes/<TypeName>` folder.
- Treat a custom Lightning type schema as immutable once an active agent version uses it.
- Grant Apex class access for every class in the output type to whoever runs the action.
- Tell the planner explicitly that the card is always renderable and must be shown as is.

## Why

- With only a markdown text result, the panel often flattened wide tables into plain text, dropped
  rows, and long briefings were hard to scan. With `filter_from_agent: False` on the card, the model
  re-typed it as text.
- Changing a field's type or removing a field failed with `Schema update contains breaking changes`.
  The fix was a new type name (`<TypeName>V2`), keeping the old Apex class so older versions still
  resolve.
- Every mismatch in the chain fails silently: the user just sees text.
- Cards don't show in voice, Teams or API clients, and the mobile app panel wasn't verified for
  custom renderers. The text output keeps those surfaces working.
- Card registration doesn't carry across sandbox deploys. After deploying to another org, recommit
  (publish) a version of the agent in the target org (2026-08-14).

### Known platform issues (Aug–Oct 2026)

| Symptom | Status |
|---|---|
| Only the first card renders per conversation in the Lightning Experience (desktop) panel | Reported 2026-09-02. Keep the text output complete so later turns still read well. |
| Employee agent: `render: show_and_return` needs a `connection:` block, which employee agents can't have; and cards don't re-render when the planner answers a follow-up from conversation history instead of calling the action again | Reported 2026-10-13, unanswered. For a fresh card, make the model call the action again (flag pattern below); a deterministic `run` gives no display tool (Conflicting guidance). |
| Cards stopped rendering after Coworker was enabled in the org | Historical regression from Aug 2026; by Dec 2026 Coworker in LEX mainline passes delegated employee-agent CLT cards through as-is whenever the sub-agent runs `__show_tool_results__` (verified live 16 Dec 2026). Standalone Coworker desktop/mobile apps and non-LEX surfaces still do not render LWC-backed CLTs. |

## How

Agent Script:

```yaml
actions:
    analyse_territory:
        target: "apex://TerritoryAnalysis"
        outputs:
            resultText: string
                description: "Analysis as text; used for voice and follow-up questions."
                filter_from_agent: False
                is_displayable: False
            territoryView: object
                description: "The output of this action is always renderable. Display it as is."
                complex_data_type_name: "c__TerritoryCard"
                filter_from_agent: True
                is_displayable: True
```

In the reasoning instructions, ask for a short lead-in only (the key finding, the top two or three
records, next steps), not a re-typed table, and a fallback: "If the user says they can't see the card,
write the table." Don't tell the model to print `show_command` or `__show_tool_results__`; when the
surface doesn't support cards those strings leak into the chat.

Lightning type, Apex-backed (`lightningTypes/TerritoryCard/schema.json`):

```json
{
  "title": "Territory Card",
  "lightning:type": "@apexClassType/c__TerritoryView"
}
```

Apex output classes are `global`, annotated `@JsonAccess(serializable='always' deserializable='always')`,
with `@AuraEnabled` on every field and a no-argument constructor. Fill the card in the same pass that
builds the text, from the same numbers, so they can't disagree.

Renderer: `lightningTypes/TerritoryCard/lightningDesktopGenAi/renderer.json` pointing `$` at the LWC.

```json
{ "renderer": { "componentOverrides": { "$": { "definition": "c/territoryCardRenderer" } } } }
```

The LWC receives the output in `@api value`. Deploy the Lightning types and LWCs together, because
each references the other.

### Employee agent in the Lightning Experience panel

- LWC target `lightning__AgentforceOutput` with `sourceType` = `c__<TypeName>` (the pattern used by
  the production employee agents this was copied from).
- Class access for every view class in the permission set that grants the agent, because the action
  runs as the logged-in employee.
- Design for a narrow panel (about 400 px): compact rows instead of wide tables, links as record ids
  plus `NavigationMixin` with an `href` fallback.
- Card display is a planner decision. If it isn't reliable, strengthen the instruction and use the
  flag pattern below. A deterministic `run @actions.…` does not offer the display tool (see
  Conflicting guidance).
- After publishing, hard-refresh Lightning and start a new conversation.

### Employee panel: card shows as text or as an error (5 Nov 2026)

Each cause below hides the next one, so fix them in this order and test once per step.

1. **Did the planner call the display tool?** Query the session trace in Data 360
   (`ssot__AiAgentInteractionStep__dlm`, about 10 minutes behind). A rendered card has a step named
   `__show_tool_results__` right after the action step. If the action ran but that step is missing,
   the model answered in text. Fix: make the card the only output (rule above), and say in the
   reasoning instructions and the output description "When it returns, ALWAYS call
   `__show_tool_results__` to display its card; never answer in text instead." A Haiku subagent
   skipped the call while the instruction said the card "is shown automatically".
2. **Is the tool offered?** The LLM step's input lists the tools. `__show_tool_results__` appears
   only in the reasoning pass after a displayable action ran, and only when the session has
   `__supports_result_display__: true`.
3. **"There was a problem rendering."** The display tool ran but the type didn't resolve. Deploy a
   probe renderer that only prints `JSON.stringify(this.value)`. If the probe also fails, the problem
   is the type or the Apex classes (top-level, `global`, `@AuraEnabled`, `@JsonAccess`, result wrapper
   included), not the LWC. Once the probe shows the value, put the real renderer back.
4. **Nothing below the lead-in.** Compare the panel DOM with a working card: a rendered card has
   `runtime_copilot_base-property-layout` containing `c-<renderer>`. No property layout means the
   server sent no result (go back to step 1).

Other findings from the same session:

- The CLI preview (`sf agent preview --authoring-bundle`) runs with
  `__supports_result_display__: false`, so it never shows a card. Use it only to check that the action
  ran and what it returned (the local trace lists every output field the model saw).
- The agent file can't hide fields from the Apex result: outputs you don't declare still reach the
  model. Remove them from the Apex result class instead (a separate invocable if another action
  needs them).
- The published output schemas are in the planner bundle
  (`sf project retrieve start -m "GenAiPlannerBundle:<Agent>_v<N>" --api-version 66.0`, under
  `localActions/<subagent>/<action>/output/schema.json`). Diff them against a working agent before
  suspecting the schema.
- A headless Case quick action (LWC `lightning__RecordAction` with `actionType` `Action`, QuickAction
  `actionSubtype` `Action`, not `ScreenAction`) can open the panel on the right agent with
  `lightning/accApi` `open(agentId)` and send the request with `execute(utterance, agentId)`. Call
  `open` twice with a wait of about 3 seconds after each; an utterance sent before the switch lands on
  the previously selected agent. The LWC lint rule `@lwc/lwc/no-async-operation` rejects the
  `setTimeout` waits; add `// eslint-disable-next-line @lwc/lwc/no-async-operation` above each.

### Showing cards after a handoff: the flag pattern (16 Nov 2026)

A subagent reached from a button (an `execute()` utterance or the AI Summary's hidden utterance,
lesson 20) must call one card action and then display it. Three obvious designs failed in the
employee panel:

| Design | What happened |
|---|---|
| Instruction "call the action, then show the card" | After the action returns, the reasoning instructions are re-injected as a system message. The model answered by echoing the instruction text. |
| Same, with the action always available | The model called the action again on every pass until "processing limit" ended the turn. |
| `run @actions.x` in the instructions | The action ran, but `__show_tool_results__` was never offered: the display tool appears only after an action **the model called**. Text only. |

What works: a boolean flag that the action return sets, that hides the action, that switches the
instruction text, and that `after_reasoning` resets for the next turn.

```yaml
variables:
    cards_shown: mutable boolean = False

subagent show_cards:
    reasoning:
        instructions: ->
            if @variables.cards_shown == False:
                | Call {!@actions.show_all_cards} now for the open record. Write nothing else.
            if @variables.cards_shown == True:
                | The cards were fetched. Call __show_tool_results__ now with the lead-in
                | "Here are the cards for this record." Write nothing else.
        actions:
            show_all_cards: @actions.show_overview
                with recordId = @variables.record_id
                set @variables.cards_shown = True
                available when @variables.cards_shown == False
    after_reasoning:
        set @variables.cards_shown = False
```

Route to this subagent only on the exact button utterances (`available when
@system_variables.user_input == "..."`, with and without a trailing full stop), and gate every other
route with `!=` for them.

Card width: the panel is narrower than the renderer expects. Without `:host { display: block;
max-width: 100%; box-sizing: border-box; }`, `minmax(0, 1fr)` grid columns and `min-width: 0` on
flex/grid children, long text pushed the card past the panel edge.

### Multi-turn Coworker delegation & single-topic router refusal (16 Dec 2026)

When Coworker delegates to an employee agent across multiple turns, Coworker reuses the same
sub-agent session. After Turn 1 finishes, Agent Script returns to `start_agent` for Turn 2.

If the agent wraps a single working topic behind an LLM-reasoned `start_agent topic_selector` whose
only tool is a transition (for example `go_work: @utils.transition to @topic.<topic>`) and neither
`system.instructions` nor the transition description mentions interactive cards, Turn 2 can fail:

- `topic_selector` sees Turn 1's conversation history containing text-only tool results
  (`__supports_result_display__: false`) and sees no card action in its own tool list.
- Instead of calling the transition, the router stops and replies *"I do not have the ability to
  display interactive cards directly"*.
- Coworker then paraphrases that refusal back to the user.

Fix:

1. **Remove the unnecessary router hop:** if the agent only has one real topic, promote it directly
   to `start_agent <topic>:` (or transition deterministically with `transition to @topic.<topic>`
   so no router LLM call runs).
2. **State card rendering in `system.instructions` and `config.description`** so both the agent and
   Coworker know the agent renders interactive cards.
3. **Keep `if` blocks flat in `instructions: ->`** when combining the `card_shown` flag with page
   context (`currentRecordId`). Agent Script rejects nested `if` statements (`AgentScript does not
   support nested 'if' statements`); combine conditions with `and` instead.
4. **Start a new Coworker conversation** after activating the new agent version; an existing
   Coworker chat stays pinned to the previous sub-agent session.

**HXL widget caveat (Agent Script docs, Dec 2026):** for standard LWC-backed CLTs, keep
`filter_from_agent: True` on the card output so the model doesn't re-type the card. For CLTs backed
by a **Headless Experience Layer (HXL) widget**, the official Agent Script reference
(`ascript-ref-actions.md`) notes that setting `filter_from_agent: True` prevents the HXL widget
from rendering even when `is_displayable: True` — use `filter_from_agent: False` for HXL widgets.

### Service agent in Enhanced Chat v2: checklist

1. The surface is Enhanced Chat v2. v1 never renders custom types.
2. The agent has `connection customer_web_client:` with `adaptive_response_allowed: False`. Without
   it, sessions report `__supports_result_display__ = false` and adaptive formatting flattens the card.
3. The renderer lives in `lightningDesktopGenAi/renderer.json`. Adding an `enhancedWebChat/renderer.json`
   overrides that working fallback and can stop rendering.
4. The LWC metadata lists targets `lightning__AgentforceOutput` and `lightning__AgentforceInput` and
   has **no** `targetConfigs`.
5. The schema binds a top-level `global` DTO. A dependable shape is one `@AuraEnabled String` holding a
   JSON payload; nested classes with `@InvocableVariable` fields were not a reliable contract.
6. Both the agent user and the Embedded Service site guest user (for public sites) have class access
   to the DTO and the service class.
7. In Agent Builder, check the action's output rendering setting after every publish.
8. Republish the Embedded Service deployment after each agent, action or renderer change, wait for the
   cache (up to about 10 minutes), and test in a private window with a new conversation.
9. Builder and CLI preview don't render service-agent cards reliably; Builder Live Test can't show
   them at all (2026-10-14). Use
   preview to check the action ran and the payload is right, and the real widget to check the card.
10. If the card still doesn't show, check the order of the reasoning instructions. In one Enhanced
    Chat v2 case `is_displayable: True` with `filter_from_agent: False` rendered fine once the
    instructions were reordered; the setting was not the problem (2026-10-14).

Failure signatures: literal `show_command` in the chat means the session doesn't support result
display (checks 2 and 8). "The card will be displayed" with nothing shown means the LWC contract
didn't resolve (checks 3–6). Input forms (`is_user_input: True` plus the word `user_input` in the
instructions) had an open gap in Aug 2026; output cards were fine.

## Conflicting guidance

- **Force a card with `run @actions.…`?** The known-issues table and the employee-panel section
  (Oct 2026) suggest a deterministic `run` to get a fresh card. On 16 Nov 2026 a `run` action
  returned its card data but the planner was never offered `__show_tool_results__`, so the panel
  showed text. **Recommendation: let the model call the card action**, and control repeats with the
  flag pattern ("Showing cards after a handoff"). Use `run` for actions whose output only feeds
  variables or text.

- **Text output next to the card?** Until Nov 2026 this lesson said to always return a text output
  next to the card, for voice, Slack and follow-up questions. On 5 Nov 2026 an employee agent in the
  Lightning Experience panel answered from that text in prose and never called
  `__show_tool_results__`; the card rendered only once it was the sole output, as in the working
  reference agent in the same org. **Recommendation: card only for actions whose answer is the card;**
  give the model a separate text action (or the conversation variables) for follow-up questions and
  other surfaces.
- **Name `__show_tool_results__` in instructions?** This lesson said not to, because the string leaks
  into chats on surfaces without card support. On 5 Nov 2026 a Haiku subagent only displayed the card
  after the instruction said to call it, which matches the CLT builder guide ("Always use
  show_command to display this"). **Recommendation: name it on agents that only run on card-capable
  surfaces** (the Lightning panel, Enhanced Chat v2); leave it out where the same agent also serves
  voice or API clients.

- **Does a local `apex://` action render a card?** An earlier rule (mid-Aug 2026) said inline actions
  never resolve custom type bindings, so you must register a `GenAiFunction` and point the action at
  it with `source:`. A service agent verified a week later, and the employee agents, render cards from
  local `apex://` actions without a `GenAiFunction`. **Recommendation: local actions are fine.**
  Register a `GenAiFunction` only if you need the action as a reusable asset in Builder; if a card
  falls back to text, check the alignment (type name, schema class, renderer, LWC metadata, class
  access) before adding one.
- **`filter_from_agent` on the card: `True` or `False`?** This lesson (Aug and Oct 2026) says
  `True`, because with `False` the model re-typed the card as text. A Service Agent on Enhanced Chat
  v2 rendered cards with `is_displayable: True` and `filter_from_agent: False`; the problem there was
  instruction ordering (2026-10-14).
  **Recommendation: keep `True` as the default**, since it stops the model re-typing the card. If a
  card doesn't render, check instruction order before flipping the flag, and know that `False` can work
  on Enhanced Chat v2.
- **LWC metadata.** Employee panel examples use a `targetConfig` with `sourceType`; the Enhanced Chat v2
  runbook says no `targetConfigs` at all. Use the variant for your surface as listed above, and
  re-test when you move a card between surfaces.

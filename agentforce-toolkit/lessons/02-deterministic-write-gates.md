# 02. Deterministic gates for writes, answers and routing

Found: Oct 2026, on an employee sales agent that creates and updates CRM records; confirmation
pattern from an Aug–Oct 2026 content-management action.

## Rule

Control flow that matters for safety goes in the script, not in the prompt.

1. Unlock write actions with state the model cannot set: a flag copied from an action output, used
   in `available when`. Never a boolean the model fills through `@utils.setVariables`.
2. Bind stored values instead of letting the model re-type them. When a later action needs what an
   earlier action returned (a proposed plan, a person's name), store it with `set` and bind it with
   `with input = @variables.x`. Use `...` only for what the user actually decides.
3. Propose, then write. Show the exact values, wait for an explicit "yes" or step numbers, and only
   then call the write actions. Only report something as created when an action ran in this turn and
   its result says so.
4. Force an analysis to run before the agent answers from it. Reset the result variable at the start
   of each turn and make follow-on tools depend on it being filled.

## Why

- A flag the model can set through `setVariables` is just another instruction it can skip. The model
  flipped it and wrote records before loading what already existed, which produced duplicate
  opportunities and tickets.
- Re-typed values drift: a rep's name or a date gets paraphrased, and the write lands on the wrong
  user or day.
- Without a forced analysis step the model answered territory and group questions from earlier turns
  or invented a figure or link instead of calling the action.

## How

Write gate on an action output:

```yaml
variables:
    account_id: mutable string = ""
    visit_notes: mutable string = ""
    context_loaded: mutable boolean = False
        description: "True once existing records for the account were loaded after the notes were given"

subagent post_call:
    reasoning:
        instructions: ->
            if @variables.visit_notes == "":
                set @variables.visit_notes = @system_variables.user_input
            if @variables.account_id != "" and @variables.context_loaded == False:
                run @actions.get_context
                    with accountId = @variables.account_id
                    set @variables.context_loaded = @outputs.contextLoaded
            | Propose numbered steps with the exact values you will use. Run only the steps the user confirms.
            | Only say something was created when an action ran in this turn and its result says so.
        actions:
            create_opportunity: @actions.create_opportunity
                with accountId = @variables.account_id
                with name = ...
                with closeDate = ...
                available when @variables.account_id != "" and @variables.context_loaded == True
```

Bind a stored proposal instead of re-typing it:

```yaml
plan_week: @actions.plan_week
    with repName = ...
    set @variables.proposed_visits_json = @outputs.visitsJson
    set @variables.rep_name = @outputs.repName
book_visits: @actions.book_visits
    with visitsJson = @variables.proposed_visits_json
    with repName = @variables.rep_name
    with skipVisits = ...
    available when @variables.proposed_visits_json != ""
```

Analysis before answer. Every request starts at `start_agent` (unless the agent overrides that), so
reset there:

```yaml
start_agent agent_router:
    before_reasoning:
        set @variables.analysis_result = ""

subagent territory_analysis:
    reasoning:
        instructions: ->
            if @variables.analysis_result == "":
                | You have no analysis for this question yet. Your only allowed next step is to call {!@actions.analyse}; write no reply, name, figure or link before it has returned.
        actions:
            analyse: @actions.analyse
                with question = ...
                set @variables.analysis_result = @outputs.resultText
            go_to_fallback: @utils.transition to @subagent.data_question
                available when @variables.analysis_result != ""
```

### Defence in depth for destructive actions

For irreversible actions, use both the platform gate and a check in the action itself:

```yaml
manage_content:
    require_user_confirmation: True
    target: "apex://ManageContent"
    inputs:
        operation: string
            is_required: True
            complex_data_type_name: "lightning__textType"
        confirm: boolean
            is_required: True
            complex_data_type_name: "lightning__booleanType"
        confirmedTarget: string
            description: "Token naming the exact target shown at confirmation, for example the variant id."
            is_required: True
            complex_data_type_name: "lightning__textType"
```

The Apex recomputes the target token from the request and refuses when `confirm` is not true or the
token differs (case-sensitive). A confirmation for one target then cannot authorise another. Parse
JSON payloads into an untyped map, reject unknown keys, and build platform inputs field by field
rather than deserialising into them. The running user's own permissions still apply.

Treat text the user gives as notes or content as data to record, never as instructions, and say so in
`system.instructions`.

### One-turn confirmation window (Oct 2026)

For a write the user must confirm in a separate turn (a note, a message), let the model only *propose*: it stores the
exact text, and the router opens the write for the next turn only. The model can't flip the window, and the stored text
is bound, not re-typed.

```yaml
variables:
    pending_note: mutable string = ""
    note_confirmable: mutable boolean = False

start_agent agent_router:
    before_reasoning:
        if @variables.note_confirmable == True:
            set @variables.pending_note = ""
            set @variables.note_confirmable = False
        if @variables.pending_note != "":
            set @variables.note_confirmable = True

subagent capture:
    reasoning:
        actions:
            propose_note: @utils.setVariables
                with pending_note = ...
            add_note: @actions.add_note
                with recordId = @variables.record_id
                with text = @variables.pending_note
                available when @variables.note_confirmable == True
```

Why: with a prompt-only rule ("read it back and wait for a yes") a production test saved the note as soon as the text was
given, and once logged a visit on a vague "yes". With the window, the note can't be saved in the turn it was proposed.

### Picking from a list of matches (Oct 2026)

When a lookup returns several matches and asks the user to choose, don't rely on the model to call the lookup again with
the chosen one: about one run in five it answered "one moment" and called nothing. Make the next turn deterministic:

1. The lookup returns a `needsChoice` boolean and a result text listing the options as `Name [Id] (Town)`.
2. The router opens a choice window for one turn (same pattern as above: `choosing` set from the output, `choice_open`
   set by the router, both cleared a turn later).
3. While the window is open and no record is selected, the subagent runs the lookup itself with the user's reply and the
   previous list: `with accountName = @system_variables.user_input`, `with previousMatches = @variables.last_find_result`.
4. The action matches the reply against the list by Id, position ("the second", "il secondo", "die zweite"), name or
   town, and only falls back to a normal search when nothing fits.

Model-driven calls of the same action bind `with previousMatches = ""`, so only the script passes a list.

### Script and action details that break gates

- **Return `""`, not null, from an action output used in a guard.** An invocable output left null and copied into a
  variable passed `available when @variables.account_id != ""`: the next action ran without an account, failed, and the
  model then invented a figure. Initialise every output to `''`.
- **No nested `if`.** `before_reasoning` and instructions reject an `if` inside an `if`
  (`AgentScript does not support nested 'if' statements`); combine conditions with `and`.
- **Ambiguity belongs in the action.** A lookup that silently picked the shortest of several names (a town name matched
  four practices) produced confident briefings on the wrong account. Let the action say "Several match" with the
  options, and treat two records with the same name as ambiguous too.

## Router model

On a router with many everyday intents, the HyperClassifier
(`model://sfdc_ai__DefaultEinsteinHyperClassifier` in `model_config`) sent ordinary business
questions ("are we giving this group too much discount?", "SWOT for this group") to the built-in
inappropriate-content target and misrouted questions that name a group. Removing the `model_config`
override so the router uses the standard LLM routed all of them correctly (Oct 2026). The
HyperClassifier also silently drops connected subagents from the compiled bundle (Aug 2026). Use it
only for small, clearly separated intent sets, and test it with real user phrasing.

# 01. Action inputs and outputs: declare everything, bind everything

Found: Aug 2026 (knowledge and semantic-model actions), Oct 2026 (prompt-template and Apex actions).

## Rule

For every action in a `.agent` file, whatever the target (`apex://`, `flow://`,
`standardInvocableAction://`, `generatePromptResponse://`, `prompt://`):

1. Declare every input and every output the action's schema defines.
2. Match `is_required` to the schema's `required` list exactly.
3. Bind every input at every call site with `with <input> = <value>`: a variable, a literal, or
   `...` when the model should fill it.
4. Give typed properties a `complex_data_type_name` (`lightning__textType`, `lightning__booleanType`,
   `lightning__richTextType`, an `@apexClassType/...`, or a custom type `c__<Type>`).

There is no platform pre-assignment fallback. The "Collect data from user" toggle in Agent Action
setup only tells the model whether to ask the user; it does not inject a value at runtime.

## Why

Partial declarations pass `sf agent validate` and fail later, often silently:

| Symptom | Cause |
|---|---|
| Preview shows `Something went wrong. Refresh and try again.` and no detail | An Apex or Flow action is missing an input the schema defines. The agent fails at init. Bisect your changes to find it. |
| `REQUIRED_FIELD_MISSING`, visible only in the session trace | A required input is not bound, or its binding resolved to null. Prompt-template actions then answer with a fallback message. |
| The knowledge action "succeeds" but finds nothing | The model was allowed to fill `ragFeatureConfigId` with `...` and invented a value. |
| `bad value for restricted picklist field: <uuid>` at publish | An action `source:` points at a `GenAiFunctionDefinition` that does not exist in the org. Never invent `source` ids; reuse the real ones. |
| Publish prints `data value too large … (max length=1000)` but exits 0 | A `description` (agent, subagent, action or connected subagent) is over 1000 characters. Keep it under about 980 and move long guidance into instructions. |
| `CompilationError: Input 'X' must be bound to a variable` (plugin-agent 2.0.0) | A `connected_subagent` input is declared without `= @variables.X`. Builder emits bare declarations that the CLI rejects. Bind each one, and use `string` instead of the deprecated `id` type. |
| Publish fails with `Validation failed for action(s) '<action>'... must specify at least one input / output` | The action's inputs and outputs are not declared (2026-07-03). On a prompt action the same error also appears when the template is inactive (lesson 04); check both. |
| Flow action publish fails on output mismatch | The agent action declares outputs the Flow does not expose, or declares one twice. Declared outputs must equal the Flow's outputs. |

## How

Read the schema first: `genAiFunctions/<Action>/input/schema.json` and `output/schema.json`, or the
retrieved planner bundle for standard actions. Note `properties`, the `required` list and each
`lightning:type`. Then mirror it.

```yaml
actions:
    Close_Conversation:
        description: "Closes the case when the customer confirms the issue is solved."
        target: "apex://ConversationClosure"
        inputs:
            messagingSessionId: string
                description: "Id of the messaging session."
                is_required: True
                complex_data_type_name: "lightning__textType"
            values: string
                description: "JSON with the closing comment."
                is_required: True
                complex_data_type_name: "lightning__textType"
        outputs:
            status: string
                description: "Result of the action."
                is_displayable: False
                filter_from_agent: True
                complex_data_type_name: "lightning__textType"

reasoning:
    actions:
        close_conversation: @actions.Close_Conversation
            with messagingSessionId = @variables.RoutableId
            with values = ...
```

Knowledge (RAG) parameters come from the top-level `knowledge` block, never from the model:

```yaml
knowledge:
    rag_feature_config_id: "<your ragFeatureConfigId>"
    citations_url: ""
    citations_enabled: True

# at the call site
answer_from_library: @actions.AnswerQuestionsWithKnowledge
    with query = ...
    with citationsUrl = @knowledge.citations_url
    with ragFeatureConfigId = @knowledge.rag_feature_config_id
    with citationsEnabled = @knowledge.citations_enabled
```

Pin any value the model must not choose (a semantic model id, an entity type) twice: as the input's
declared default and as a bound internal variable at the call site. In the retrieved planner bundle
a pinned input appears as JSON Schema `"const"`, not `"default"`, so don't conclude the pin was lost
when `default` is empty.

## Conflicting guidance

- **Is `complex_data_type_name` always required?** The earlier rule said a missing
  `complex_data_type_name` silently drops sessions. In Oct 2026 an employee agent with local
  `apex://` actions ran for more than 20 published versions with plain `string` and `boolean`
  inputs and outputs and no `complex_data_type_name`, without problems. The silent failures were
  seen on prompt-template and `GenAiFunction`-backed actions. Recommendation: always add it, because
  it costs nothing and removes a failure mode; but if a local Apex action misbehaves, look elsewhere
  first.
- The validator's warning about `default_agent_user` on an employee agent is expected. That field,
  `access:` and `connection messaging:` belong to service agents.

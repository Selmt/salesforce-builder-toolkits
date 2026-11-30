# 18. Sending a message to an agent from a flow screen (`lightning/accApi`)

Found: Oct 2026 (an employee agent started from a button on a record-page screen flow, API 68.0,
desktop Lightning). Confirmed by a throwaway spike and a panel test as the demo user on 28 Oct 2026.
Background: public field reports Apr–Oct 2026 quoting
<https://developer.salesforce.com/docs/platform/accsdk/guide/acc-api.html> (the page itself could
not be read; re-check the signatures there).

## Rule

- An LWC can open the Lightning Agentforce panel and post a message to a chosen agent with
  `import { open, execute } from 'lightning/accApi'`. This works from a `lightning__FlowScreen`
  component inside a screen flow on a record page.
- `open()` and `execute(utterance, botId)` both return a Promise that resolves to `undefined`. Await
  `open()`, then `execute()`. A rejection is the only failure signal; there is no reply payload.
- `botId` is the agent's `BotDefinition` Id (`0Xx…`), not a version, so republishing doesn't change
  it. Don't hard-code it: Flow Get Records on `BotDefinition` by `DeveloperName` deploys and works
  (checked for an admin user only), and the flow passes the Id to the LWC.
- The message shows in the chat as a user message, so the rep sees what was sent, and the targeted
  agent answers it, not the default assistant.
- Text only, no variables. Put record Ids in the message (18-char, next to a human label such as the
  case number) and let the agent's action fill its inputs from it. To catch a wrong Id, have the
  action return a "Cases read: …" line and have the agent open its answer by naming those records.
- **A second `execute()` in the same conversation can be answered from the first one's data.** If the
  action output is stored in a variable (`set @variables.x = @outputs.y`) and the prompt injects it
  whenever it isn't empty, the model sees the old records and may answer the new message without
  calling the action. An instruction to "check the Id matches" didn't stop it. Clear the variable in
  the subagent's `before_reasoning` so every turn starts empty, and tell the model to call the
  action on every turn (follow-ups too) with the Ids from the latest message.
- Give the flow's `BotDefinition` lookup a fault connector to the same screen, and have the LWC show
  why the button is disabled when no Id arrives; otherwise a missing grant shows a dead button.
- Needs API 67.0+. Desktop Lightning Experience only, no mobile.
- The user needs access to the agent (`agentAccesses` permission set, lesson 05). Expected from
  lesson 05; not tested without the grant.

## Why

Nobody had confirmed that `accApi` works from a flow screen component, as opposed to a record page
LWC. It does. The calls give you no answer back, so all checking happens in the agent (the
"Cases read" line) and in the trace.

Known flaky (Oct 2026): after a custom Lightning type card was shown in the panel, later
`execute()` messages were routed wrongly. Prefer plain-text replies in an agent driven by `execute()`.

## How

```js
import { open, execute } from 'lightning/accApi';

async handleClick() {
    this.sending = true;
    try {
        await open();
        await execute(this.message, this.agentId);
        this.status = 'Sent to <Agent>.';
    } catch {
        this.status = "Couldn't open <Agent>. Open the Agentforce panel and try again.";
    } finally {
        this.sending = false;
    }
}
```

Clearing stored action output before each turn (sibling of `reasoning` in the subagent):

```
subagent <analysis>:
    before_reasoning:
        set @variables.record_text = ""
        set @variables.read_error = False
    reasoning:
        instructions: ->
            | ... For a follow-up question, call {!@actions.get_records} again with the Ids from the
              most recent button message in the conversation.
            if @variables.record_text != "":
                | {!@variables.record_text}
```

Jest has no stub for the module; mock it inline:

```js
jest.mock('lightning/accApi', () => ({ open: jest.fn(), execute: jest.fn() }), { virtual: true });
```

## Verify

1. Preview the agent with `--use-live-actions` (lesson 06), sending the exact message the button
   will send. In `sf agent trace read -s <SID> -f detail -d actions`, check that the action inputs
   equal the Ids sent, in order.
2. Click the button as a real user in desktop Lightning: the panel opens, the message shows, and the
   targeted agent replies.
3. Send two button messages with different Ids in one preview session, then a follow-up. Each turn's
   trace must show an action call with that turn's Ids. Before the `before_reasoning` fix, turn 2
   had no call and its answer described the first record (28 Oct 2026).

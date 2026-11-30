# 07. Voice for employee agents

Found: Oct 2026, employee sales agent in the Salesforce Mobile App. Checked against field reports on
17 Oct 2026.

## Rule

- Agentforce Voice for an **employee agent** in the Salesforce Mobile App needs a `modality voice`
  block in the **flat (V1) format**: `voice_id` plus `outbound_speed`, `outbound_stability` and
  `outbound_similarity`.
- The microphone in the mobile input bar is plain dictation. It arrives as text and needs no voice
  configuration. Agentforce Voice is the separate voice button at the bottom right of the input bar.
- Edit voice settings in the script, not in Builder's visual editor.
- Adapt answers per turn with `@system_variables.current_modality`.

Confirmed by the employee-agent voice product team: a flat `modality voice:` block with `voice_id`,
`outbound_speed`, `outbound_stability` and `outbound_similarity` must be added to the Agent Script
(2026-10-14).

### Prerequisites outside the script

- The org permission `AFVoiceForAEAEnabled`, granted through the employee-agent voice pilot
  (2026-09-22).
- Release: the pilot couldn't be enabled on 264.3 or 264.4; fixed in 264.5 (2026-09-04).
- If the voice icon is missing in the mobile app, a core bug hid it; fixed on 22 Sept 2026 for 264
  sandboxes, then rolled to 262 orgs (2026-09-22).
- Voice V2 (the nested format) is listed as beta in the 262.14 release notes (2026-08-20).

## Why

- With the nested format from the docs (`persona_id`, `model`, `language_settings`), the employee
  agent ignored the chosen voice. The voice product team requires the flat format for employee agents;
  it is what switches on voice in the mobile app and in Builder's voice settings.
- Editing voice in Builder added flat properties next to the nested ones, and the draft then failed
  with `Cannot mix V1 and V2 voice properties` (our own observation; a check of field reports on 17 Oct 2026
  found no other report of this message). In the same edit Builder also added an Enhanced Chat
  connection and a `VoiceCallId` variable that the employee agent didn't need.
- Long answers, tables, links and record ids are unusable when spoken.
- Desktop panel voice for employee agents was still a pilot in Oct 2026.

## How

```yaml
modality voice:
    voice_id: "<voice hash id from the voice catalog>"
    outbound_speed: 1
    outbound_stability: 0.5
    outbound_similarity: 0.75
```

Spoken answers, per subagent:

```yaml
reasoning:
    instructions: ->
        if @system_variables.current_modality == "voice":
            | VOICE CONVERSATION: answer in at most three short spoken sentences, direct answer first. No tables, lists, links, record ids, headings or markdown. Round money to whole units and say it naturally. Offer to send the full list to the screen instead of reading every row. For proposals that need confirmation, read at most three steps and ask for a yes.
        | ... normal instructions ...
    actions:
        analyse: @actions.analyse
            with question = ...
            with modality = @system_variables.current_modality
```

Passing `modality` into Apex actions lets the action itself return a spoken form (ids stripped,
tables reduced to a few short lines), which is more reliable than asking the model to condense a long
result.

Languages: set `language.additional_locales` (for example `"en_GB,it,de"`). If voice keeps answering
in the default language, set the user's Salesforce language to the target language and retry.

Custom Lightning type cards don't render in voice (lesson 09). Keep a text output next to every card.

Product and account names that speech recognition gets wrong: lesson 11. The flat block accepts
`inbound_keywords` (verified 20 Oct 2026). Its `pronunciation_dict` has no effect, because the flat
block runs on v3 Conversational.

### Turn-taking settings (compiled 31 Oct 2026, phone test pending)

The flat block also takes the turn-taking settings from the Agent Script docs (`ascript-blocks.md`, "Voice Variables"):

```yaml
modality voice:
    voice_id: "<voice hash id>"
    outbound_speed: 1
    outbound_stability: 0.5
    outbound_similarity: 0.75
    additional_configs:
        speak_up_config:
            speak_up_first_wait_time_ms: 30000
            speak_up_follow_up_wait_time_ms: 30000
            speak_up_message: "I'm still here when you need me."
        endpointing_config:
            max_wait_time_ms: 1500
```

- Why: in a real employee session, 22 of 60 spoken inputs were fragments of the previous sentence ("I wanted to know how
  many patient cases" / "I've sold" / "into my…"), and the agent answered each fragment; the default "Hey, I'm sorry, are you
  still there?" came six times, in English during an Italian conversation. A longer endpointing wait should keep sentences
  together; longer speak-up waits suit reps who are driving. `speak_up_message` is one string, so it can't follow the language.
- Verified: both land in the compiled planner bundle (`voiceDefinition.additionalConfigs`, `speakUpConfig` and
  `endpointingConfig`). Not yet verified: the effect on the phone.
- `inbound_filler_words_detection: True` validates and publishes but compiles to `inboundFillerWordsBool: false`, so it has
  no effect on the employee flat block (like `pronunciation_dict`).
- A check of field reports (31 Oct 2026): endpointing often does not fix fragments. Raising `max_wait_time_ms` from 3000 to 5000 made
  no visible difference in one support case, and premature endpointing on pauses was closed as "Not a bug" with no
  setting to change. Values below 1000 ms made the agent stop hearing the caller. A minimum wait
  (`minWaitTimeMs`, which reduced interruptions in the voice team's data) is legacy-only: the validator rejects
  `min_wait_time_ms` (`Unknown field ... Did you mean 'max_wait_time_ms'?`). Speak-up follow-ups come after first plus
  follow-up wait.

### Turn-taking update (4 Nov 2026)

- **Only `max_wait_time_ms` exists today, and it is a ceiling.** In real sessions the end-of-turn predictor ended
  turns after 0-10 ms of silence (`ENDPOINTING_STEP`: `endpointing_total_ms`), so a higher maximum doesn't keep
  sentences together. Since late Oct 2026 the predictor splits answers more often.
- **`min_wait_time_ms` was not available yet (Nov 2026).** The validator rejects it until it ships.
- **Agent-side meanwhile:** `@system_variables.last_reply.interrupted` and
  `@system_variables.last_reply.interrupted_heard_text` (since 262.14, voice only; 2026-09-23) tell the agent that the
  user cut it off and what they heard. Copy them into a variable in the router's `before_reasoning` (gated on
  `current_modality == "voice"`) and reference that variable in the instructions, so the agent treats the next
  message as a correction or continuation. They validate and publish in an employee agent (4 Nov 2026); the
  effect on the phone is not yet verified.

```yaml
before_reasoning:
    set @variables.interrupted_heard = ""
    if @system_variables.current_modality == "voice" and @system_variables.last_reply.interrupted == True:
        set @variables.interrupted_heard = @system_variables.last_reply.interrupted_heard_text
```

- **Remove what has no effect:** `pronunciation_dict` (v3 ignores it) and `inbound_filler_words_detection`
  (compiles to false). `outbound_speed` and `outbound_similarity` are also ignored by v3 but belong to the format
  the product team asked for, so keep them.
- **Desktop:** employee-agent voice in the desktop browser is a pilot; without `AFVoiceForAEAEnabled` the microphone
  shows only in Agent Builder's preview (2026-11-03).
- **Language switching mid-session** exists only in the nested (V2) format, which employee agents can't use yet.

### Voice-only subagents

To give voice its own, shorter flow (for example visit prep and post-visit notes), add separate voice
subagents. Gate the router's transitions on the modality: the text version gets
`available when @system_variables.current_modality != "voice"`, and the voice twin gets `== "voice"`.
Every new request still passes through the router, which in voice can only pick the voice twin. There
is no way to jump straight into a subagent when voice starts; the welcome message comes first.

### Testing voice without a phone (checked in field reports, 21 Oct 2026)

- **Agentforce Voice on desktop** puts a voice button in the Lightning Experience panel for the same
  agent. It's the pilot "Agentforce Voice for Employee Agent on LEX", accepting orgs until the end of
  Nov 2026.
  - Demo orgs are enabled on request in a support case.
  - Customer orgs need a nomination through the R&D programme record linked in that channel.
- **Salesforce app debug builds:** an iOS simulator build and an Android emulator build, on
  [Mobile Debugging](https://developer.salesforce.com/tools/mobile-debugging). There are three
  catches:
  - They need full Xcode or Android Studio.
  - The public build lagged behind the store app (it was version 258 in Feb 2026).
  - No field report mentioned Agentforce Voice working in a simulator.
- **Agentforce Builder's voice preview** is mentioned in Help. It's quick to try, but it's unclear
  whether it applies employee-agent settings such as keyword boosting.
- **Text preview** (`sf agent preview`) never sets `current_modality` to voice, so voice branches stay
  untested there.

## Conflicting guidance

- **This lesson (31 Oct 2026)** said a longer endpointing wait "should keep sentences together". Real sessions
  showed the predictor ends turns long before the maximum, so `max_wait_time_ms` alone doesn't help; see the
  4 Nov update above.

- **This toolkit's README (until Oct 2026)** said `modality voice` is for telephony voice agents and
  that mobile voice needs nothing. The second half is right only for dictation. Agentforce Voice for
  employee agents in the mobile app needs the flat `modality voice` block.
- **The official Agent Script docs** (bundle dated 17 Sept 2026) call the flat format "legacy",
  say it still works, and recommend the nested format for new configurations; the nested format is
  the only way to pick a voice model such as Flash v2. For **service and telephony voice agents**,
  follow the docs. For **employee agents**, use the flat format, as the employee-agent voice product team
  confirmed (2026-10-14), and accept that you can't select a voice model. Both sources agree that the two formats
  can't be mixed in one script.

# 11. Misheard product and account names in voice

Found: Oct 2026, employee sales agent with Agentforce Voice in the Salesforce Mobile App (flat voice
block, lesson 07). Checked against field reports, the Agent Script docs (bundle of 8 Oct 2026) and Salesforce
Help on 20 Oct 2026.

## Rule

Use three layers, each for what it can do:

1. **Keyword boosting** (`inbound_keywords`) so speech recognition expects your brand and product names.
   It works in the flat block. Maximum 100 terms. Boost the **spoken** form as well as the written one.
2. **Resolve names in the action, not in the model.** The action takes the name as the user said it and
   matches it deterministically: known mishearings, spelling similarity, and distinctive words from the
   CRM catalogue. Unknown or ambiguous input returns a question, never a guess.
3. **Read back the official name** before writing ("A <PRODUCT> demo, digital. Shall I create it?").

Don't count on the pronunciation dictionary in an employee agent: the flat block runs on ElevenLabs v3
Conversational, which ignores it.

## Why

- Speech recognition turns uncommon names into common words. A product spoken like "Sirius" came back
  as "Series X3". The model passed "Series X3" as the brand, the action didn't recognise it and fell back
  to a default, and the agent created an opportunity for the wrong business line.
- Keyword boosting makes the right word more likely, but not certain. Salesforce Help: use it for
  "uncommon words, proper nouns, product names, and industry-specific terms", "capitalize keywords as
  you want them to appear in transcripts", "limit to 100 keywords", and only after testing shows
  recognition errors ([Customize the Persona of Your Agent](https://help.salesforce.com/s/articleView?id=ai.agent_configure_voice_settings.htm&type=5)). Per-user keyword lists aren't available, and boosted brand terms were reported to be
  recognised intermittently (2026-07-23).
- The pronunciation dictionary only changes how the agent **says** a word, never how it hears it.
  Even for speaking it is limited:
  - The voice team's list of error states: "Custom pronunciation on V3. Only Flash v2 / v2.5 honor
    IPA/CMU." (2026-09-09). The
    docs are stricter: Flash v2 only, English only, and Flash v2.5 "doesn't support custom
    pronunciation" (`agent-script-docs/agent-script/ascript-voice.md`).
  - With the flat syntax there is no model selector, so its `pronunciation_dict` entries aren't
    applied (support case, 2026-09-26).
  - Help lists "limited support for pronunciation dictionary settings" for French, German, Italian,
    Spanish and Portuguese, and none for Japanese
    ([Agentforce Voice Considerations](https://help.salesforce.com/s/articleView?id=ai.agentforce_voice_considerations.htm&type=5)).
- A vector search index is the wrong tool for names. Mishearings are phonetic and spelling errors, not
  differences in meaning, and short catalogue names ("Handpiece", "Analogs") embed poorly. An
  in-memory match over a few hundred products is instant, free, testable and returns one answer.
  Keep search indexes for questions about the products (brochures, instructions for use).
- Field teams had no standard answer. One team's prompt generated up to eight spelling
  variants and searched for each, which its engineer said doesn't scale (Oct 2026).
  The same question for "hundreds of complex product names" was still open.

## How

### 1. Keyword boosting in the flat block

```yaml
modality voice:
    voice_id: "<voice hash id>"
    outbound_speed: 1
    outbound_stability: 0.5
    outbound_similarity: 0.75
    inbound_keywords:
        keywords:
            - "<BRAND>"
            - "<PRODUCT>"
            - "<PRODUCT> X3"
            - "<Spoken form, e.g. Sirius>"
            - "<Big customer group>"
```

Check that it was published: retrieve the planner bundle (lesson 05). The bundle shows
`<inboundKeywords>{"keyterm":[...]}</inboundKeywords>` next to the unchanged `<voiceIdentifier>`.
Don't use the nested names (`inbound.keywords`) in a flat block; the two formats can't be mixed.

Pick brands, product lines people say out loud, and the spoken form of names that sound like common
words. Leave out generic words such as "abutment" or "scanner": boosting them makes the recogniser
hear them where they weren't said.

### 2. Deterministic matcher in Apex

Have the action input take the name as said:

```yaml
brand: string
    description: "The brand or product exactly as the user said it, e.g. '<BRAND>', '<PRODUCT> X3'. The action works out brand and solution. If the result says it could not tell or mentions more than one brand, ask the user; never guess. Read back the 'Product understood' value."
```

The matcher (one class, called before any record is built):

1. **Normalise.** Lowercase, strip accents and punctuation.
2. **Aliases.** Use a map of known names and mishearings to a target, a brand code plus a solution:
   `"<mishearing>" → <BRAND_B>`, `"<spoken form>" → <PRODUCT>`.
   - Accept a mishearing that is an ordinary word ("series") only next to a context word such as a product-line name or "demo".
   - Never add an alias that is one letter away from a common word. "serius" would fuzzy-match
     "series".
3. **Fuzzy match.** For tokens of at least 6 letters, compare against single-word aliases and catalogue
   words with `1 - getLevenshteinDistance(a, b) / max(len)`. Accept from 0.8 up; shorter tokens need an
   exact match.
4. **Catalogue words.** Read active `Product2` names with their brand field once per transaction. Keep
   a word only if it appears under exactly one brand you can map to an opportunity brand. Shared parts
   such as accessory names drop out automatically. Add a stop-word list for
   catalogue noise ("without", "discount", "accessories").
   - Wrap the query in try/catch: users whose licence has no products get "sObject type 'Product2' is
     not supported", and they should still get alias matching.
5. **Decide.**
   - One specific target: use it.
   - Two or more specific targets: return a question ("mentions more than one brand").
   - Generic words ("<BRAND> <category>") decide only when nothing specific was said.
   - Nothing found: return a question.
   - Remove any "take the first four letters" or "default to <solution>" fallback.
6. **Result.** Start the result text with `Product understood: <official name>` and tell the agent, in
   the system instructions, to name it in the reply and to use official names in proposals.
7. **Inputs.** Match on the brand input first. Use brand plus the record name only when the brand
   input is generic or unknown.

Test before publishing:
- Unit tests for each known mishearing, a fuzzy case, a catalogue word, a shared part (must ask), two
  brands (must ask), and nonsense (must ask).
- An anonymous Apex dry run of 20–30 typical phrases against the real catalogue, which catches noisy
  catalogue words that unit tests can't.
- A preview with live actions (lesson 06), then a phone test.

Account names use the same idea: a `LIKE` on the most selective spoken word, then Levenshtein over
the candidates, with a small bonus when the city matches.

## Conflicting guidance

- **Our own earlier note (Oct 2026)** said keyword boosting needs the nested voice format. It doesn't:
  `inbound_keywords` in the flat block publishes and is stored in the planner bundle (verified
  20 Oct 2026). The nested format is still needed to choose a voice model (lesson 07).
- **The Agent Script docs** list `pronunciation_dict` as a flat-block variable without saying that the
  flat block's v3 model ignores it. Follow the voice team and the docs' own model table: custom
  pronunciation needs Flash v2 (English). That requires the nested format, which employee agents
  don't support yet (lesson 07). Until then, fix how the agent says a name with spelling in the
  instructions or the action result, not with the dictionary.

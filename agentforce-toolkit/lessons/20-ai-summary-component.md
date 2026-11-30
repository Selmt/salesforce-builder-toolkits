# 20. AI Summary record page component and its "Ask Agentforce" button

Found: Nov 2026 (Service Console case pages, sandbox and a second sandbox, API 66.0). Confirmed by
panel tests as an admin and as a service user on 13–16 Nov 2026.

## Rule

- The AI Summary component on record pages is the Industries component
  `industries_common:generateSummaryWrapper`. Its page properties:

  | Property | Meaning |
  |---|---|
  | `generativeAIHeaderLabel` | Card title |
  | `generativeAIDisclaimer` | Text under the summary |
  | `generativeAIPromptTemplateName` | `valueList` of template API names (more than one gives a picker) |
  | `generativeAIPromptTemplateType` | `valueList` of allowed template types: `einstein_gpt__fieldCompletion`, `einstein_gpt__recordSummary`, `einstein_gpt__flex` |
  | `isCachingEnabled` | Reuse the last summary instead of calling the LLM on every page load |
  | `agentforceRestrictedPromptTemplateName` | Templates the "Ask Agentforce" button may hand over |

- The summary is rendered with `lightning-formatted-rich-text`. HTML with inline styles and links
  survives, scripts and buttons with handlers don't. To get a custom look without a custom LWC, have
  the template return a finished HTML card and tell the model to return it unchanged.
- Build that HTML in an Apex template resource (`{!$Apex:<Class>.Prompt}`), not in the prompt. A
  Flex template on Claude Haiku 4.5 with "Return the HTML card below exactly as it is" kept the
  markup, but rewrote HTML entities such as `&ndash;`. Escape only `& < > "` and use plain
  characters elsewhere.
- Field Generation templates get Edit and Save buttons on the card (the user can edit the text and
  write it to the field). Flex templates show the summary read-only.
- "Ask Agentforce" on the card shows an agent picker, then opens the panel on the chosen agent and
  sends a **hidden** utterance: `Continue from the preceding conversation`. The panel shows "Selected
  Ask Agentforce from <card title> on <Object> record page", not the utterance. Route on both texts
  in the agent, each with and without a trailing full stop (a router action `available when
  @system_variables.user_input == "Continue from the preceding conversation" or ...`), and gate every
  other route with `!=` for the same texts, otherwise the router picks whatever topic matches.
- Check which page each profile actually gets before saying "it's on the page". In one org System
  Administrators were assigned different Lightning pages than the service users, so the admin
  testing the change never saw it. Query the page assignments (or open the page as both users), and
  add the component (or a tab) to every page the testers use.

## Why

- The component has no public documentation of its properties; they were read from a retrieved
  FlexiPage that used it.
- The hidden utterance cost three agent versions: the first routed on the displayed text (never sent),
  the next ones matched but then looped or echoed instructions (see lesson 09, "Showing cards after
  a handoff").

## How

FlexiPage component instance:

```xml
<componentInstance>
    <componentInstanceProperties>
        <name>generativeAIHeaderLabel</name>
        <value>Case Summary</value>
    </componentInstanceProperties>
    <componentInstanceProperties>
        <name>generativeAIPromptTemplateName</name>
        <valueList><valueListItems><value>Case_AI_Summary</value></valueListItems></valueList>
    </componentInstanceProperties>
    <componentInstanceProperties>
        <name>generativeAIPromptTemplateType</name>
        <valueList>
            <valueListItems><value>einstein_gpt__fieldCompletion</value></valueListItems>
            <valueListItems><value>einstein_gpt__recordSummary</value></valueListItems>
            <valueListItems><value>einstein_gpt__flex</value></valueListItems>
        </valueList>
    </componentInstanceProperties>
    <componentInstanceProperties>
        <name>isCachingEnabled</name>
        <value>false</value>
    </componentInstanceProperties>
    <componentName>industries_common:generateSummaryWrapper</componentName>
    <identifier>aiSummary</identifier>
</componentInstance>
```

Template: Flex, one input `Case` (SObject), one Apex resource that returns the HTML, content
"Return the HTML card below exactly as it is. Do not add, remove or rewrite anything." When in
doubt about property values, retrieve a page that already uses the component and copy them.

## Conflicting guidance

None found yet. Re-check the property list after each release; the component is managed and its
properties can change.

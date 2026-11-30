# 19. How the Agentforce analytics app model computes its KPIs

Found: Oct–Nov 2026, rebuilding the Agentforce Service Agent Analytics dashboards (chat, messaging and email agents) on
precomputed tables in a production org, and matching every chart against the app's own model
(`Service_Agent_Analytics_SDM_<ORG_ID>`, locked). Each definition below was reproduced in SQL and matched the live
numbers. Re-check after app updates.

## Rule

Before you explain, rebuild or question an Agentforce analytics number, take its definition from here (or from the app
model's calculated fields), not from the metric's label.

| KPI | How the app computes it |
|---|---|
| Unique interactions (denominator of the rates) | `COUNTD` of `TURN` interactions; the cards also filter interaction type `!= SESSION_END` and the agent API name |
| Error rate | Interactions with an error step / TURN interactions. Error step: error message not null, not blank, not `NOT_SET` or `None`, and not both `"message":"None"` and `"source":"mgr.step.error"` |
| Success rate | Interactions with an `ACTION_STEP` that is not an error step / TURN interactions |
| Instruction adherence | Steps whose `InstructionAdherence` category is `High` / steps with any adherence category (category rows hang on the step's generation id) |
| Toxicity | Average of **all eight** `TOXICITY` category values (including `safety_score`) for `OUTPUT` content of steps with a generation: step generation → content quality (`contentType OUTPUT`) → category (parent = quality id) |
| Quality score | Moment tags whose definition has reference `std_Quality_Score`, one row per score. Until 2026-08-15 one definition (developer name `Quality_Score`, label "Relevance Score"), since then one per agent (`std_Quality_Score_<agent>_V1`, label "Quality Score"): filter on the reference, not the developer name. Per topic, a score counts once in every topic its moment's interactions touch |
| Intent | Moment tag of the definition named "Optimization Request Category" |
| Deflected / abandoned | Latest `std_Deflection_Score` tag above 3 = deflected; latest `std_Abandonment_Score` `TRUE` with deflection ≤ 3 = abandoned; unengaged = no message from a `USER` participant (`MessagingEndUser` or `User`) |
| Engaged (app field `Engagement_Status_clc`) | The session has at least one message of type `Input` (`FIXED` on the session) |
| Deflection rate | `Deflected_Sessions_clc` / `Engaged_Sessions_clc`, and the numerator counts **engaged and deflected** sessions only. Greeting-only sessions (one agent `Output` message, no customer input) can still carry a deflection score above 3; a rebuilt rate that counts every deflected session over engaged sessions overstates the rate (+1.7 points over a year in one org, and a "Not Set" topic above 100 %). Average time to deflection, by contrast, averages every deflected session, engaged or not |
| Task resolution | Latest `TaskResolution` category of the session's steps (`FULLY_RESOLVED`, `PARTIALLY_RESOLVED`, `UNRESOLVED`); sessions without one are null (label them, a null bar breaks page filters) |
| Session duration | First TURN start to last TURN end of ended sessions, local clock difference, **only turns that have a message** |
| Topic of a router turn | Turns with topic `NOT_SET` take the session's topic: the highest *labelled* topic, else the highest topic API name. Guardrail topics (Off Topic, Reverse Engineering, Prompt Injection, Inappropriate Content) have no label |
| Escalated (app field `Escalation_Status_clc`) | **Never true.** It checks `CLOSED_TRANSFERRED` and `SESSION_END` steps, but `SESSION_END` interactions have no messages and the model reaches steps through messages. Outcome charts on the app field show no escalations and spread those sessions over Abandoned, Deflected, Not Resolved and Not set |

## Why

- A customer asked why the legacy chat agent showed an escalation rate of 0. The field never fires (above).
- Two working definitions replaced it, and they differ a lot (last 30 days, one production org): "went to a human"
  (session ended `CLOSED_TRANSFERRED` or ran `Route_Case_to_Human`) gave 14% of chat sessions; "tried to escalate"
  (also the escalation topic or an `escalation` step) gave 26%. Agree the definition with the business before building
  it, and show both if needed (escalation rate and handover rate).
- In an outcome pie, Escalated takes precedence: a session that tried to escalate is not Deflected or Abandoned. Changing
  the escalation definition therefore moves sessions between every outcome slice.

## Scores change retroactively (Nov 2026)

Deflection and abandonment come from session tags that the platform can **rescore for the whole history**. Every
dashboard that takes the latest tag (the app does) then changes its past numbers overnight, with no change in the
model, the transforms or the dashboard.

- Seen in one production org: full rescorings on 24 Aug, 22 Oct, 29 Oct and 15 Nov 2026. The last one gave 5,830 chat
  sessions (one year of history) a new `std_Deflection_Score`; 626 sessions became deflected and 147 stopped being
  deflected, and one month's deflection rate went from 12 % to 30 %. Users read it as "the dashboard changed overnight".
- Who or what starts these runs was not visible in the data. Ask the agent owner whether they re-ran the scorers, and
  agree with the business whether reporting should use the latest score (the app's choice) or freeze the first one.
- Check it before you look for a bug: count sessions per tag creation date. A day with hundreds or thousands of
  sessions spanning months of session dates is a rescoring run.

```sql
SELECT substr(CAST(a.ssot__CreatedDate__c AS VARCHAR), 1, 10) AS scored_on,
       COUNT(DISTINCT a.ssot__AiAgentSessionId__c) AS sessions,
       MIN(s.ssot__StartTimestamp__c) AS first_session, MAX(s.ssot__StartTimestamp__c) AS last_session
FROM ssot__AiAgentTagAssociation__dlm a
JOIN ssot__AiAgentTag__dlm tg ON tg.ssot__Id__c = a.ssot__AiAgentTagId__c
JOIN ssot__AiAgentTagDefinition__dlm d ON d.ssot__Id__c = tg.ssot__AiAgentTagDefinitionId__c
JOIN ssot__AiAgentSession__dlm s ON s.ssot__Id__c = a.ssot__AiAgentSessionId__c
WHERE d.ssot__SourceTagReferenceName__c = 'std_Deflection_Score'
GROUP BY 1 HAVING COUNT(DISTINCT a.ssot__AiAgentSessionId__c) > 300 ORDER BY 1
```

- To show the effect, compare old and new scores per session: the latest tag created before the run against the
  tag from the run (above 3 or not), and count the four combinations.
- Also check "numbers changed" reports for a different timeframe first: a range that starts before the first
  session gives the same numbers as "everything up to the end date", and metric cards then show no "vs. prior
  period" line.

## How

- Session trace DMOs: `ssot__AiAgentSession__dlm`, `ssot__AiAgentInteraction__dlm`,
  `ssot__AiAgentInteractionStep__dlm`, `ssot__AiAgentInteractionMessage__dlm`, `ssot__AiAgentSessionParticipant__dlm`,
  `ssot__AiAgentMoment__dlm`, `ssot__AiAgentMomentInteraction__dlm`, tags in `ssot__AiAgentTagAssociation__dlm` /
  `ssot__AiAgentTag__dlm` / `ssot__AiAgentTagDefinition__dlm`; quality in `GenAIContentQuality__dll` and
  `GenAIContentCategory__dll` (`detectorType`, `category`, `value`, `parent`).
- The session DMO can return duplicate rows for one id: `GROUP BY ssot__Id__c` before joining, or counts inflate.
- The app model is locked and its fields can't be overridden in an extension. To change a definition, add a new field in
  an extension and repoint the charts, or build a standalone reporting model.
- The content-category DLO is mostly toxicity and PII rows (tens of millions). Filter on `detectorType` early.

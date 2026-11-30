# 16. Reading real user sessions from the session traces

Found: Oct 2026, debugging "the agent doesn't understand X" reports from testers of an employee agent.
Checked in a sandbox on 21 Oct 2026.

## Rule

- To see what a real user asked and what the agent did, query the Agentforce session trace DMOs in
  Data 360. Use them before guessing, and before reproducing anything.
- **Sessions run under "Log in as" are recorded under the admin's own user id.** Only the session
  start is stored: no messages, no steps, no agent. If testers impersonate reps, the traces can't show
  their conversations, so reproduce them with the panel script (lesson 06).
- Sessions with the default Agentforce assistant have no agent participant from your agent. If a
  tester's sessions show none, they probably weren't talking to your agent at all.
- Traces arrive with a delay of minutes to hours. An empty result for the last hour proves nothing.

## Why

- A tester said the agent "doesn't understand territories". All 36 of the tester's sessions since the
  previous day were empty in the traces:
  - Each session showed only a start row and the tester's own user as participant, although she had
    logged in as a rep.
  - None showed an agent participant.
- Reproducing as the rep showed two causes:
  - the panel opened on the default assistant;
  - in the real agent, the territory action scoped the rep too narrowly (lesson 17).

## How

The DMOs are `ssot__AiAgentSession__dlm`, `ssot__AiAgentSessionParticipant__dlm`,
`ssot__AiAgentInteraction__dlm`, `ssot__AiAgentInteractionStep__dlm` and
`ssot__AiAgentInteractionMessage__dlm`. Query them with Data 360 SQL (Query API, `d360_query_sql`
through the Data 360 MCP, or Apex).

Find messages about a topic:

```sql
SELECT m.ssot__AiAgentSessionId__c AS s, m.ssot__MessageSentTimestamp__c AS t,
       m.ssot__AiAgentInteractionMessageType__c AS typ, m.Modality__c AS modality,
       SUBSTRING(m.ssot__ContentText__c, 1, 300) AS txt
FROM ssot__AiAgentInteractionMessage__dlm m
WHERE m.ssot__MessageSentTimestamp__c >= TIMESTAMP '<yyyy-mm-dd hh:mm:ss>'
  AND m.ssot__AiAgentSessionId__c IN (
      SELECT DISTINCT ssot__AiAgentSessionId__c FROM ssot__AiAgentInteractionMessage__dlm
      WHERE LOWER(ssot__ContentText__c) LIKE '%<word>%')
ORDER BY s, t
```

- `typ` is `Input` (the user) or `Output` (the agent).
- `Modality__c` is `text` or `audio`. Voice turns are stored as transcribed text, so a misheard name
  shows up exactly as the agent received it.
- Match words in every language the users speak ("territ" also catches "territorio"; German needs
  "Gebiet").

A user's sessions, and how much each recorded:

```sql
SELECT p.ssot__AiAgentSessionId__c AS s, MIN(s.ssot__StartTimestamp__c) AS started,
  (SELECT COUNT(*) FROM ssot__AiAgentInteractionMessage__dlm m WHERE m.ssot__AiAgentSessionId__c = p.ssot__AiAgentSessionId__c) AS msgs
FROM ssot__AiAgentSessionParticipant__dlm p
JOIN ssot__AiAgentSession__dlm s ON s.ssot__Id__c = p.ssot__AiAgentSessionId__c
WHERE p.ssot__ParticipantId__c = '<18-char user id>'
GROUP BY p.ssot__AiAgentSessionId__c ORDER BY started DESC LIMIT 40
```

- **Which agent and version handled a session:** the participant with role `AGENT` has a
  `GenAiPlannerDefinition` id. Map it with
  `SELECT Id, DeveloperName FROM GenAiPlannerDefinition WHERE Id IN (...)`.
  - `DeveloperName` ends in `_vNN` for a published version.
  - Builder and CLI preview sessions show `PlannerPreview-<uuid>` instead.
- **Routing and action detail:** join `ssot__AiAgentInteractionStep__dlm` on
  `ssot__AiAgentInteractionId__c`. `ssot__Name__c` is the subagent or action, and
  `ssot__InputValueText__c` / `ssot__OutputValueText__c` hold the action input and result. For CLI
  previews, `sf agent trace read` is faster (lesson 06).

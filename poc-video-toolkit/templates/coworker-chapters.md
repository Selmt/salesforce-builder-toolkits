# <Series title>: a <role>'s day with Agentforce Coworker

## Evidence from production

- Source: Agentforce Session Tracing, <org>, <date range>; <n> conversations, <n> users,
  <n> with at least one action (`scripts/coworker/stdm_flows.py`).
- Top flows (one job per conversation):

| Flow | Conversations | Typical next step |
|---|---|---|
| <for example: log a visit> |  |  |
| <account overview> |  |  |

- Rep-day pattern: <for example: prepare in the morning, log about an hour later, batch-log at end of day>.
- Real phrasings to reuse: <first messages, follow-ups, one-word replies>.

## Chapters

| # | Chapter | Real pattern it replays | Prompts (one chat, multi-turn) | Who answers | Writes | Start page |
|---|---|---|---|---|---|---|
| 1 | Meet Coworker | First conversation of the day | Deck slides, then search bar and Ask | — | No | Record page |
| 2 | Prepare | Overview, then the most common next steps | `Generate account overview for this account` → … | Coworker | No | Record page |
| 3 | Before the meeting | Contact or opportunity overview | … | Coworker | No | Record page |
| 4 | After the meeting: log it | Most common job | `Use <AGENT> to log my meeting with <CONTACT> at <ACCOUNT> …` → clarification → `Yes` → `View the logged event` | <AGENT> via Coworker | One record | Record page |
| 5 | Tidy up | Follow-up task, update notes | `Use <AGENT> to create a follow up task …` → `Yes` | <AGENT> | Task, update | Same chat |
| 6 | End of day | Several logs in a row | One message per visit | <AGENT> | Records | Record page |
| 7 | Quick checks | Single lookups | `<SERIAL> check on <ACCOUNT>` | Coworker | No | Record page |
| 8 | Who does what | Coworker vs agent | `What happened at this account this week?` → `Use <AGENT> to …` | Both | No | Record page |
| 9 | Skills | Repeated prep chain | Skills → New → describe → Confirm → `Run <skill> for <ACCOUNT>` | Coworker | One skill | Coworker page |
| 10 | History | Continue an old chat | Recents → open chat → follow-up | Coworker | No | Coworker page |
| 11 | Setup (admins) | — | Setup → Agentforce Coworker, read-only walkthrough | — | No | Setup |

## Decisions before recording

- Demo records (real or fictional) and who may see the videos.
- Exact writes per chapter, baseline query, clean-up plan (task deletion may be blocked).
- Recording user (non-admin persona with Coworker and <AGENT> access).
- Voice (audition two), slides allowed from the official deck.
- Mouse and keyboard reserved for the takes (time window agreed with the operator).

## Take log

| # | Take file | What happened on screen | Keep / retake |
|---|---|---|---|
|  |  |  |  |

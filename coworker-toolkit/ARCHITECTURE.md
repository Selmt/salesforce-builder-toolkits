# Architecture: Coworker, a custom sales agent, and Data 360

How to split the work between Agentforce Coworker and a custom employee agent when sales reps ask
questions over CRM and large Data 360 sales tables. Based on a medtech sales org (September–October
2026) with a ~5.6M-row ERP sales DMO refreshed weekly, plus product guidance gathered at the time and
A check of field reports on 17 October 2026.
Product behaviour changes quickly; re-check anything marked with a date.

## Recommended shape

```mermaid
graph LR
    U[Rep in the Agentforce panel or mobile app] --> C[Coworker: entry point]
    C -->|hand-off, driven by agent descriptions| S[Custom sales agent: Agent Script]
    S --> A[Apex actions: CRM SOQL + Data 360 SQL]
    S -->|open questions only| Q[Data Q&A agent]
    A --> D[(Data 360 DMOs, Calculated Insights)]
    C -->|text search| I[(Search index on a DMO)]
```

- **Coworker is the front door**, good at finding records and text. It hands off to the custom sales
  agent for planning, briefings, sales figures and confirmed writes.
- **The custom agent does the arithmetic** through Apex actions that build SQL from fixed inputs and
  return pre-formatted text.
- **The Data Q&A agent is a strict fallback** for open data questions the curated actions cannot
  answer. Routing details are in `../agentforce-toolkit/lessons/`.

## What a Coworker search index can and cannot do

Adding Data 360 as a Coworker data source builds a search index over a DMO. Facts as of October 2026:

- **DMO required, not DLO.** DLOs cannot be added. Map the data to a DMO first; semantic models,
  Calculated Insights and row-level security need a DMO too.
- **Text search, not aggregation.** It indexes text fields and retrieves matching rows. No source showed
  SUM, GROUP BY or ranking; querying DMOs this way was described as probabilistic and a known gap (August 2026). "Top 10 practices by growth" or "net sales by brand" will not be answered correctly.
- **About 14 chunks per row.** Coworker made one chunk per text field value (country code, brand, order
  type, a customer number…) plus one JSON chunk of the whole record. For a ~5.6M-row table that projects
  to about 78M chunks and as many vectors. Every vector is billed. This ratio is our own measurement;
  A check of field reports on 17 October 2026 found no confirmation of it. Other orgs reported 8–17 Coworker
  indexes and DMOs producing 10M+ chunks (2026-08-05).
- **"Complete" doesn't mean every batch made it.** A build can show complete while later batches
  failed (out of memory); the index then holds chunks from the successful batches only (an engineer,
  2026-08-27). Compare
  distinct source records in the chunk table with DMO rows after a build, not only during it.
- **A DMO data source can get stuck "In Progress"** for real, not just slow (2026-10-08). Use the
  progress check below to tell the two apart before opening a case.
- **No custom index, retriever or parser.** Coworker can't use a custom search index, retriever or
  parser.
- **Builds take hours** on a large DMO, almost all of it embedding (peak about 300k vectors per minute,
  usually slower). Chunk and vector counts matching mid-build only mean one batch is finished.
- **Every data change triggers a billed re-index.** A weekly full reload of millions of rows re-embeds
  the table every week.
- **What is billed.** The product team: ingestion and indexing are billed; querying is free for unmetered seats. Confirm
  the allowance against the contract before sizing an index.
- **One data space**, chosen once at activation.

A table of codes, amounts and dates is a poor fit for a search index. Use it for objects with real text
(notes, descriptions, documents).

## Options for answering sales questions

| Option | Good for | Limits that mattered (Sept–Oct 2026) |
|---|---|---|
| **Apex + Data 360 SQL** in a custom agent | Exact, filtered, aggregated numbers for one account or a ranking, returned as text. Field teams reported about 5 s versus about 14 s for prompt-based pipelines. | Prefer `sfsqlquery` (GA 14 Sept 2026, API 68) or `querySql` (v3). Billed per rows processed (roughly 2–3 credits per 1M rows, an estimate), so a GROUP BY over a full raw table costs credits even when it returns one row. The user needs Data Cloud access. |
| **Coworker with Data 360 as a data source** | Finding records by text; looking up a DMO row | See the section above. |
| **Semantic model + Tableau Next agent** | Free-form analytical questions; Coworker can hand off to it | Needs Tableau Next licences and a semantic model on DMOs. Answers vary run to run (about 90% accuracy after tuning), 30–120 s latency. |
| **Calculated Insight + Copy Field onto Account** | Headline numbers on every account (last-12-month sales, trend, top brand) readable by any agent, list view or report with SOQL, no query cost per conversation | Copy Field only works from single-dimension insights (one value per account per field). Insights recompute every 6, 12 or 24 h; batch runs cost credits per rows processed. |
| **Data graphs** | A fast pre-joined view of one account | Not for ranking across accounts. About 200 KB per record and at most 1,000 related rows per object; the standard action has no filters; passing whole graphs into prompts invented data 30–40% of the time in one field test. Real-time graphs do not follow non-key joins. |
| **Prompt templates / retrievers** | Unstructured content (playbooks, protocols) | Not suited to adding up figures. |

## Recommendations

1. **Keep curated Apex actions for numbers.** Let the agent choose only from fixed lists (measure,
   grouping, filters, sort, max rows) and let Apex build the SQL. Group by currency so amounts in
   different currencies are never added, compute rates and trends in Apex, follow every result page, and
   return one pre-formatted text block plus a few scalar outputs.
2. **Map large facts to a DMO and pre-aggregate.** Point actions at a Calculated Insight instead of the
   raw table where possible. Profile the grain first: in the medtech org customer × brand × month was only
   about 7× smaller than the raw lines, while one row per account was the size that made a real
   difference (hence Copy Field).
3. **Copy headline KPIs onto Account** with a single-dimension insight so the planner, Coworker and
   reports can rank thousands of accounts with plain SOQL.
4. **Make Coworker the entry point and write a strong agent description.** Hand-off is driven by agent
   descriptions, and field reports (September 2026) said it often happened only when the user named the
   agent. Describe who the agent is for, what it does, the data it uses, and typical phrasings ("plan my
   week", "prep me for my visit", "how are sales at…", "I just left the practice"). Test hand-off with
   unnamed, everyday questions.
5. **Use Data Q&A as a fallback, not a router target for everything.** Load semantic enrichments first
   (`../data360-semantic-enrichments-toolkit/`).
6. **Add row-level security** before reps rely on Data 360 figures, because Data 360 SQL ignores CRM
   sharing (`../data360-governance-toolkit/`).
7. **Keep writes behind confirmation.** The agent proposes, the user confirms, then Apex writes;
   email is a saved draft, never sent. Agent Script patterns for this are in
   `../agentforce-toolkit/lessons/`.

## Agent shape that worked

Hub-and-spoke: a router subagent classifies intent into planning, preparation (briefing), sales
analysis, territory analysis, post-call capture and off-topic, with sideways hand-offs where the
conversation naturally continues (plan → prepare → post-call). One invocable Apex class per action,
`with sharing`, each with a test class. Record context from the Lightning panel (`currentRecordId`,
`currentObjectApiName`) so "this account" works from any record page, resolving contact, opportunity
and case pages to their account.

## Conflicting guidance: does Coworker call the Data Q&A agent?

| Source | Position |
|---|---|
| A Tableau Next team member (2026-08-29) — older | The only (default) agent Coworker uses for data is the Tableau agent; it will not call Data Q&A. |
| A field engineer (2026-10-16) — newer | Coworker can call both the Data Q&A agent and the Tableau Next agent as subagents. |

**Recommendation:** the newer statement says yes, but verify in your org before designing around it.
The recommended shape above doesn't depend on it: the custom sales agent calls Data Q&A as its own
fallback.

## Hosted MCP for building

To query and build Data 360 from Cursor while developing, see `../data360-hosted-mcp-toolkit/`.

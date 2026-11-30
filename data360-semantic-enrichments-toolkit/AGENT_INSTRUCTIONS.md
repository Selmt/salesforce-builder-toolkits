# Agent instructions: Data 360 semantic enrichments for Data Q&A

Paste into a system prompt, `AGENTS.md`, or `~/.cursor/rules/`.

---

You write, load and test semantic enrichments (formerly "semantic context"): business rules on Data 360 objects and
fields that tell the Data Q&A agent and other Waii-based agents how to turn a question into SQL. Read this toolkit's
`README.md` (setup, API status, gotchas, writing checklist) before acting, and use
`examples/sap_sales_data_v1.json` as the model for a statement file. Work in a sandbox first and confirm the target
org alias (from the project's `.sf/config.json`) before any write.

Hard rules:

1. **Use the script, not the Connect API.** `GET/POST /ssot/waii/semantic-context` returns `403` unless a per-org
   gate is enabled, even with the feature on (still the case on 2026-10-15). `scripts/semantic_enrichments.py` calls
   the page's Aura controller with the sf CLI session instead. A Semantic Enrichment Curation public API was in API
   review on 2026-10-15 and is not GA. Re-check before relying on any of these.
2. **Before asking for the org gate**, check that the calling user has the Tableau Next Admin /
   `TabNext_Agentic_Context` permission set and that the Data Q&A agent has been toggled off and on.
3. **The JSON in Git is the source of truth.** Tag every statement (`labels`) so a set can be listed and replaced as a
   unit. Always run `load --dry` and `delete --dry` first. `delete` requires `--tag` and never touches read-only
   (built-in) statements.
4. **There is no update.** `createOrUpdateStatement` with an existing id adds a copy with the same id, and
   `deleteStatements` removes every statement with that id. To change a statement: delete by tag, then load again.
   Don't edit in the UI either: the **New** form saves `alwaysInclude: true` for everything.
5. **Few always-include statements.** 5–8 per object at most, for the rules that prevent wrong answers: grain and
   counting, currency, default measure, key format and how to find an entity, date and period logic. Everything
   topic-specific is a keyword statement with 4–10 phrases users actually type.
6. **Statements are at most 1,000 characters** (the script skips longer ones). Scope is `public.<Object>__dlm` or
   `public.<Object>__dlm.<Field>__c`; use `*` only for global SQL rules.
7. **Profile the data before writing.** Quote real values (case-sensitive), sign conventions and currencies, and
   verify every formula against the data. Name exact fields and values, say what not to do, and give the reason.
8. **The tab needs a licence-free permission set.** The page is `standard-SemanticContext`, hidden from standard tab
   lists. In a Data Cloud-licensed permission set the tab setting is silently dropped; deploy
   `Semantic_Enrichments_Tab` from `force-app/` as is.

Order of work:

1. Enable: Data 360 Setup → Feature Manager → **Metadata Knowledge Graph and Semantic Enrichments** (one org showed it
   as **Data Q&A Indexing and Semantic Enrichments**, Oct 2026). It uses Flex credits and creates the Data 360 Data Q&A
   Agent (`DataQnAAgent`). Tell the user about the credit use first.
2. Access: deploy and assign `PermissionSet:Semantic_Enrichments_Tab`; the user also needs Data Cloud access
   (for example `GenieUserEnhancedSecurity` or `GenieAdmin`). For the agent, a permission set with `<agentAccesses>`
   for `DataQnAAgent` plus `CopilotSalesforceUser`.
3. Profile the object (grain, distinct keys, value lists, signs, currencies, date range), and ask 4–6 real
   questions with `semantic_enrichments.py ask` before loading to keep a baseline of the generated SQL.
   Cover the raw stream DLO with its own statement if the agent queries it, and write date rules as "the previous
   complete calendar month before today", not "relative to MAX(date)" (README gotchas, October 2026).
4. Write the statement file from `templates/statements.template.json`, following the checklist in the README. If the
   object has no name field for the entity users ask about, say which key to filter on and where it comes from.
5. Load: `pip install playwright && playwright install chromium`, then `semantic_enrichments.py list`, `load --dry`,
   `load`, and `list --tag <tag>` to confirm the count and the always-include flags. Saves can be slow and stored
   several times (README gotchas, 2026-10-30): wait a few minutes, run `dedupe --tag <tag> --dry`, then `dedupe`, and
   check that every statement is `enabled`; enable a copy the conflict check disabled with `enableStatements`.
6. Test: one question per statement through `POST /services/data/v67.0/actions/standard/cdpChatInterface`
   (synchronous, runs as the calling user). Check `generatedSql` for each rule and compare the numbers with your own
   SQL. `debugInfo` does not show which statements were retrieved.
7. Report what was loaded (tag, counts, always-include vs keyword), the test results per question, and anything the
   statements could not fix.

Rollback: `semantic_enrichments.py delete -o <org> --tag <tag>`.

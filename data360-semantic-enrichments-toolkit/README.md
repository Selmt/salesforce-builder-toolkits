# Data 360 semantic enrichments toolkit

How to add business rules ("semantic enrichments", formerly "semantic context") to Data 360 objects
so the Data Q&A agent and other Waii-based agents query them correctly, and how to manage them when
the API is gated. Worked example: 15 statements for a multi-million-row SAP sales object at a medtech sales
org (October 2026).

## Contents

| Path | What it is |
|---|---|
| `scripts/semantic_enrichments.py` | List, load and delete statements through the page controller (headless Chromium, sf CLI session). |
| `templates/statements.template.json` | Statement file format with placeholders. |
| `force-app/main/default/permissionsets/Semantic_Enrichments_Tab.permissionset-meta.xml` | Licence-free permission set that makes the Semantic Enrichments tab visible. |
| `examples/sap_sales_data_v1.json` | Worked example: 5 always-include + 10 keyword statements for `Sales_Data__dlm`. |
| `AGENT_INSTRUCTIONS.md` | Hard rules and order of work to give an AI agent. |

## What it is

Semantic enrichments are rules attached to a Data 360 object or field that tell the agent how to turn
a question into SQL: which measure is the default, which filters always apply, what a value means,
which column holds the customer key. Retrieval works in two ways:

- **Always include**: injected into every query that touches the object or field. Keep these to the
  few rules that prevent wrong answers (grain, currency, default measure, key format, date logic).
- **Lookup summaries**: keywords; the statement is included only when the question matches one. Use
  4–10 short phrases users actually type ("returns", "discount rate", "eShop").

Scope is `public.<Object>__dlm` or `public.<Object>__dlm.<Field>__c` (use `*` only for global SQL rules).
Statements are limited to 1,000 characters..

## Setup in an org

1. **Feature Manager:** Data 360 Setup → Feature Manager → turn on **Metadata Knowledge Graph and
   Semantic Enrichments**. One org showed the feature as **Data Q&A Indexing and Semantic Enrichments** in October
   2026 (Oct 2026). It indexes Data 360 every 2 hours on schema changes and uses Flex credits.
   Turning it on also creates the **Data 360 Data Q&A Agent** (`DataQnAAgent`).
2. **Tab:** the page is the tab `standard-SemanticContext` (URL `/lightning/n/standard-SemanticContext`).
   It is not in the standard tab list and can only be granted by a **custom permission set without a
   licence**. Put it in a Data Cloud-licensed set (for example a copy of Data Cloud Architect) and the
   deploy succeeds but the tab setting is silently dropped. Deploy and assign the included set:

   ```bash
   sf project deploy start -o <org> -m PermissionSet:Semantic_Enrichments_Tab
   sf org assign permset -o <org> --name Semantic_Enrichments_Tab --on-behalf-of <user>
   ```

   Users also need Data Cloud access (for example `GenieUserEnhancedSecurity` or `GenieAdmin`).
   In a retail production org (October 2026) a System Administrator with Data Cloud Architect reached the
   page, and the script worked, without this permission set. Run `list` first and deploy the set only if the
   script cannot capture the page session.
3. **Agent access:** grant `DataQnAAgent` with a permission set containing `<agentAccesses>` plus the
   standard `CopilotSalesforceUser` permission set for the Agentforce panel.

## Loading statements

```bash
pip install playwright && playwright install chromium
python3 scripts/semantic_enrichments.py list   -o <org> --tag sales_data
python3 scripts/semantic_enrichments.py load   -o <org> --source my_statements.json --dry
python3 scripts/semantic_enrichments.py load   -o <org> --source my_statements.json
python3 scripts/semantic_enrichments.py delete -o <org> --tag sales_data --dry
python3 scripts/semantic_enrichments.py dedupe -o <org> --tag sales_data --dry   # one copy per statement
python3 scripts/semantic_enrichments.py enable -o <org> --tag sales_data         # switch disabled ones back on
python3 scripts/semantic_enrichments.py export -o <org> --out backup.json     # same format load reads
python3 scripts/semantic_enrichments.py ask    -o <org> "Net sales in the UK by month?"   # prints generated SQL
```

Tag every statement (`labels`) so a set can be listed and replaced as a unit. `load` skips statements
whose text already exists; `delete` only touches statements with the given tag and never read-only
(built-in) ones. Keep the JSON in Git and treat it as the source of truth.

## Testing whether statements are applied

The Data Q&A agent sends every question to the standard action `cdpSubmitChatMessage` (Waii,
asynchronous). Its synchronous sibling `cdpChatInterface` returns the generated SQL and the answer in
one call, so you can test statements without the agent UI (runs as the calling user):

```bash
curl -s -X POST "$INSTANCE/services/data/v67.0/actions/standard/cdpChatInterface" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"inputs":[{"userUtterance":"What were net sales in the UK by month?","dataSpaceName":"default"}]}'
```

Write one question per statement and check `generatedSql` for the rule (filter, measure, COUNT
DISTINCT, grouping by currency). `debugInfo` does not list which statements were retrieved. Compare
the numbers with your own SQL. Worked-example results (Oct 2026): 4 of 4 questions followed the rules;
one rate was rounded to a whole number because the generated SQL cast to `DECIMAL` without a scale,
which a statement on rate precision can fix.

## The API, and why the script uses the page controller

- The Connect API is `GET/POST /services/data/v67.0/ssot/waii/semantic-context[/update]`. It returns
  `403 FUNCTIONALITY_NOT_ENABLED` unless the Waii team enables a per-org gate, even when Feature Manager and the page are on.
- Still gated (Oct 2026): on 2026-10-15 `GET /ssot/waii/semantic-context` returned `403` with "This feature
  is not currently enabled for this user", although **Data Q&A Indexing and Semantic Enrichments** was on in
  Feature Manager (the label that org showed for the feature). Two related bugs
  suggest the gate is not only per org: an open issue (access depends on the Tableau Next Admin /
  `TabNext_Agentic_Context` permission set) and an open issue (the feature flag stays off until the agent is
  toggled). Before asking for the org gate, check that the calling user has that permission set and that the
  Data Q&A agent has been toggled off and on.
- A "Semantic Enrichment Curation" public API spec went to API review on 2026-10-15. It is not GA; keep using the
  page controller (Oct 2026).
- The page calls Aura actions on `ui.cdp.components.controllers.semanticcontext.SemanticContextController`:
  `getSemanticStatements`, `createOrUpdateStatement(statement JSON, dataSource)`,
  `deleteStatements(ids, dataSource)`, `enableStatements`, `disableStatements`, `getDLOs`, `getDMOs`,
  `getObjectFields`. The statement JSON fields are `id, statement, labels, scope, enabled,
  alwaysInclude, critical, lookupSummaries`.
- A public CRUD API for semantic enrichments was not available when checked (Oct 2026); re-check before relying on it.

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Tab not found in TabDefinition, REST `/tabs` or App Launcher | It is `standard-SemanticContext` and hidden from standard lists | Licence-free custom permission set (above) |
| Tab deploy succeeds but tab still invisible | Permission set has a Data Cloud licence | Move the tab to a licence-free set |
| Every statement saved from the form is always-included | The **New** form has no always-include setting and saves `alwaysInclude: true` | Load with the script (sets the flag from the JSON) |
| Editing creates a duplicate | `createOrUpdateStatement` with an existing id adds a copy with the same id | Delete, then load again with an empty id |
| Deleting one copy removes both | `deleteStatements` deletes every statement with that id | Same: delete and re-create |
| Object picker finds the wrong object | Search on the label also matches Coworker index objects (`SearchResults … chunk__dll`) | Search by API name, pick "`<Object>__dlm (DMO)`" |
| Script captures no session | Playwright's sync API only delivers events inside its own calls | Wait with `page.wait_for_timeout`, not `time.sleep` |
| Statements loaded with `always_include: true` come back as `critical=True` in `list` (retail production org, 2026-10-22) | The page stores always-include statements as critical; the script did not set it | Expected; no action |
| The agent queries the raw ingestion DLO (`<Stream>__dll`) instead of the DMO and ignores DMO-scoped rules (retail production org, 2026-10-22) | Statements are retrieved per object; a DLO is a separate object | Add one always-include statement scoped to the DLO that points to the DMO and repeats the rule that prevents the worst error |
| "Last month" resolves to the incomplete current month (retail production org, 2026-10-22) | A statement said to interpret dates relative to `MAX(<date>)`; with daily data the maximum is in the current month | Say "'last month' is the previous complete calendar month before today's date; no date up to today is in the future". "Relative to today" alone made the agent label the period as future in its SQL |
| Each save takes 6–9 minutes, ends with "An internal server error has occurred", and the statement appears 2–5 times, the extra copies disabled with the warning "identical to the existing context statement" (manufacturing sandbox, 2026-10-30) | `/cdp-catalog/v1/waii/semantic-context/update` answered `429` after 125 s or `504` after 180 s; core retries 3 times ("Failed to update semantic context: Retrying failed to complete successfully after 3 attempts") and every attempt is stored. Reads stayed under 1 s. Each save runs a model-based conflict check | `load` now re-reads the list after an error and carries on if the text is stored. Load once, wait a few minutes for late copies, then `dedupe --tag <tag>` (keeps one copy per text and scope, enabled first). platform logs: core pod index, `"waii/semantic-context" <org id>` shows status and latency |
| A replacement statement is saved disabled with a warning that an existing statement "already covers this", although the old one was deleted first (manufacturing sandbox, 2026-10-30) | The conflict check still compares against the deleted statement | Check `enabled` after every load. Enable the new copy with the controller action `enableStatements({"ids": [<id>], "dataSource": "datacloud"})`, then `dedupe` |
| Every Data Q&A question (agent or `cdpSubmitChatMessageDataQA`) fails with `Failed to submit Waii chat message: Retrying failed to complete successfully after 3 attempts`, although `DataQnAAgent` exists and is active | One known cause is org indexing not completed after the feature was turned on (support thread) | Feature Manager: turn **Metadata Knowledge Graph and Semantic Enrichment** off and on, wait 10–15 minutes. If it persists, check the size of the request (next row) before escalating |
| The same error, but only for some users or requests (customer production org, 2026-10-23) | The request is too large: Waii answers `400 "Invalid request content"` on `/v1/waii/chat/submit` when `additionalContext` is above about 4,096 characters (4,096 accepted, 5,000 refused); core retries 3 times and shows only the generic error. Here a scope text listing 369 territory ids (7,884 characters) for a user at the top of the territory tree | Keep `additionalContext` under 4,000 characters: pass a few ids and let the SQL expand them (for example through a territory-ancestor table) instead of listing every id. Diagnose on the core pod index: search `"Waii Chat Submit API error"` with the org id |
| After loading new statements, **older** statements with the same tag are disabled, for example the tier rule and "Establishment Name is empty" (retail production org, 2026-11-09: 4 of 28 off, no warning in `load`) | The conflict check runs on every save and can switch off existing statements that overlap the new one, not only the new copy | After every load: `export` and check `enabled`, or run `enable --tag <tag>` and export again |
| The Data 360 Marketing Agent picks wrong segment attributes (an empty field, a subtier, a lookalike) although enrichments describe the right ones (2026-11-09) | It reads enrichments only partly when it chooses segment attributes | Scope segment rules to the segment-on object and the transaction object; in the Coworker skill, also write object and attribute names into the hand-off (`../mc-next-toolkit/runbook/11-coworker-campaign-flow.md`) |
| Data Q&A takes country from a messaging contact point (WhatsApp/OTT) and finds no rows (2026-11-09) | No statement says where country lives | One always-include statement on the address object and on the member object naming the country field and the join |

## Conflicting guidance

| Topic | Current | Superseded | Source |
|---|---|---|---|
| What gates the Connect API | A per-org gate, and possibly also user-level access (the Tableau Next Admin / `TabNext_Agentic_Context` permission set) and an agent toggle (Oct 2026). | "It returns `403 FUNCTIONALITY_NOT_ENABLED` unless the Waii team enables a per-org gate", with the org gate as the only cause. | |

## Writing statements: checklist

1. Profile the data first (grain, distinct keys, value lists, sign conventions, currencies) and
   quote real values. Verify formulas against the data before loading.
2. Always-include (5–8 per object at most): grain and counting, currency, default measure, key
   format and how to find an entity, date and period logic.
3. Keyword statements for everything topic-specific: alternative measures (ordered vs invoiced),
   rates (discount, return), value lists per field (scope to the field), channels, document types,
   trends, codes without descriptions, technical fields to ignore.
4. Name exact fields and values, say what not to do, and give the reason in one clause. When one value is stored in
   several spellings (trailing zero-width space, casing), say that they are the same value and must be counted
   together, and give the normalising expression with the expected count. A statement that only explained the
   spellings and said "filter with LIKE" made the agent report them as separate statuses (manufacturing sandbox,
   2026-10-30).
5. If the object lacks a name field for the entity users ask about (customer, customer site), say which
   key to filter on and where it comes from.
6. Ask 4–6 real questions before loading and keep the generated SQL as a baseline. In a retail
   production org (October 2026) the baseline showed the agent summing order headers and their lines,
   counting ledger rows as orders and searching an empty location field; 17 statements fixed all of it
   (6 of 6 answers matched SQL).
7. If a DMO is fed by more than one stream (for example a journal DMO that also receives ledger rows),
   say which `DataSourceObjectId__c` value to filter on in an always-include statement.
8. Write dates as calendar rules relative to today (see the "Last month" gotcha), and add a DLO-scoped
   statement when the raw stream table is also visible to the agent.

## Sources

-
-
-
-
-
- (statement format, BP-to-semantic-context translation)
- [Help: Manage semantic enrichments](https://help.salesforce.com/s/articleView?id=data.c360_a_manage_semantic_enrichments.htm&language=en_US&type=5)

# 13. CRM Analytics as a data source: the MCP beta and SAQL from Apex

Found: Oct 2026, employee sales agent whose sales figures come from Data 360 while the customer's
security model lives in CRM Analytics (a dataset security predicate). Researched with field reports, the
hosted MCP docs and read-only checks in a sandbox and a production org on 21 Oct 2026.

## Rule

- A hosted **CRM Analytics MCP server** exists, called `crma-beta`. It's an open beta (264.5, Winter
  '27), read-only, and runs as the user with CRM Analytics row-level security.
  - Use it from Cursor for ad-hoc questions and for checking figures.
  - Don't make it an agent's main data source before GA and before its Flex
    Credit pricing is known.
- Without MCP, Apex can query CRM Analytics directly with `ConnectApi.Wave.executeQuery(saql)` as the
  running user. The dataset predicate applies natively, and the query costs no Flex Credits.
- If you rebuild a CRM Analytics predicate as Data 360 governance policies, check every branch of it.
  A branch that needs a field the Data 360 data doesn't have can't be rebuilt, and those users then
  see less in Data 360 than in CRM Analytics.

## Why

- **Status:** official reference
  [CRM Analytics MCP Server (Beta)](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/crm-analytics-mcp.html).
  - It shipped with the 264.5 patch, with a staggered regional rollout (2026-09-22).
  - The product team confirmed open beta, so no pilot agreement is needed.
- **Tools (read-only):**
  - folders: `list_folders`, `get_folder`
  - datasets: `list_datasets`, `get_dataset`, and `get_xmd` for the field schema
  - queries: `execute_query`, SAQL only, and the query must end with `limit`
  - dashboards and lenses: `list_dashboards`, `get_dashboard`, `list_lenses`, `get_lens`

  The product team lists 10 tools; one team reported seeing more (2026-10-19).
- **Auth:** per-user OAuth with PKCE through an External Client App; shared service-account tokens
  aren't supported. Calls count against the org's Analytics API limits.
- **From an employee agent:** the product team's guide "Use CRM Analytics with Agentforce Coworker" (Oct 2026) has three steps:
  1. Turn on `crma-beta`.
  2. Register it in Setup → Agentforce Registry.
  3. Target `platformMcpTool://analytics/crma-beta/execute_query` (and the other tools) from Agent
     Script actions.

  The catch: same-org per-user MCP auth for Agentforce was still rolling out with 264.7 on 8 Oct. Treat
  it as unproven until tested in your org. The model also writes the SAQL, which is less predictable
  than fixed Apex queries, and one question takes about four tool calls.
- **Measured** (sandbox, System Administrator with no role or territory):
  - The same SAQL returned **0 rows** both over REST (13 ms server time) and from Apex
    `ConnectApi.Wave.executeQuery` (106 ms, 44 ms CPU). So the predicate is enforced, admins included.
  - **The Apex call counts as 1 callout:** it can't run after uncommitted DML in the same
    transaction, and the 100-callouts-per-transaction cap applies.
- **Sandbox datasets can be months old.** A sandbox only has the data from its last refresh, while
  production refreshes daily. Compare figures only after checking the dataset's `lastModifiedDate`.

## How

Check status and the dataset (read-only):

```bash
# hosted MCP servers and whether they are active
sf api request rest "/services/data/v68.0/api-catalog/mcp-servers" -o <ORG>
# dataset, row count, predicate and last refresh
sf api request rest "/services/data/v66.0/wave/datasets?q=<DatasetName>" -o <ORG>
sf api request rest "/services/data/v66.0/wave/datasets/<datasetId>/versions/<versionId>" -o <ORG>
```

SAQL from Apex (runs as the user, predicate applied):

```apex
String saql = 'q = load "<datasetId>/<versionId>"; '
    + 'q = group q by \'<Year>\'; '
    + 'q = foreach q generate \'<Year>\' as y, count() as n, sum(\'<NetSales>\') as s; '
    + 'q = limit q 100;';
ConnectApi.LiteralJson result = ConnectApi.Wave.executeQuery(saql);
Map<String, Object> body = (Map<String, Object>) JSON.deserializeUntyped(result.json);
```

Cursor (`~/.cursor/mcp.json`), after turning the server on and creating an External Client App with
the Cursor callback URLs (see `salesforce-mcp-servers` rule):

```json
"CRMA-Sandbox": {
  "url": "https://api.salesforce.com/platform/mcp/v1/sandbox/analytics/crma-beta",
  "auth": { "CLIENT_ID": "<consumer key>" }
}
```

Production URL: `https://api.salesforce.com/platform/mcp/v1/analytics/crma-beta`.

To test row-level access properly, run as a real rep. An admin with no role sees nothing under a
role- or territory-based predicate.

## Conflicting guidance

- **Same-org MCP calls from an agent (Aug 2026):** an agent calling hosted MCP servers in the same org was "not
  yet supported".
- **product team guide (16 Oct 2026):** it works through the Agentforce Registry and `platformMcpTool://`.
- **Which to follow:** the product team guide for new builds, but verify the per-user auth gate in the target
  org first.

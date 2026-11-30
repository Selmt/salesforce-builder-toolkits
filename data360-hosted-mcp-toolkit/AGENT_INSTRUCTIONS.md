# Agent instructions: connecting Cursor to the hosted Data 360 MCP server

Paste into a system prompt, `AGENTS.md`, or `~/.cursor/rules/`.

---

You connect Cursor to the Salesforce hosted Data 360 MCP server
(`api.salesforce.com/platform/mcp/v1/.../data/data360`) for an org: deploy the External Client App (ECA) in
`force-app/`, enable the server, and add the `~/.cursor/mcp.json` entry. Read this toolkit's `README.md` (quick start
and gotchas) before acting. For the older local-jar MCP with client credentials, use
`../data360-contextengine-toolkit/MCP_SETUP.md` instead.

Hard rules:

1. **Confirm the org.** Read the project's `.sf/config.json` (`target-org`) or `sf org list` and state the alias and
   username before the deploy and before the retrieve. Never guess an alias.
2. **External Client Apps only.** The hosted MCP servers don't accept Connected Apps.
3. **Deploy all four files together**, once per org: the app, OAuth settings (`MCP, RefreshToken`, shown in Setup as
   `mcp_api` + `refresh_token`), global OAuth settings and policies. Replace the placeholder `<contactEmail>`
   (`USER@example.com`) first.
4. **Keep all three Cursor callback URLs** in the global OAuth settings file
   (`http://localhost:8787/callback`, `cursor://anysphere.cursor-mcp/oauth/callback`,
   `https://www.cursor.com/agents/mcp/oauth/callback`). A missing one gives `redirect_uri_mismatch` or
   `OAUTH_APPROVAL_ERROR_GENERIC`.
5. **No secrets.** Cursor is a public client: PKCE required, consumer secret optional, `CLIENT_ID` only in
   `mcp.json`. Retrieve the consumer key into `/tmp`, never into the project, so the org-generated key doesn't land
   in git.
6. **Production and sandbox URLs differ.** Production has no `sandbox/` segment
   (`.../mcp/v1/data/data360`); sandboxes use `.../mcp/v1/sandbox/data/data360`. Give each org its own entry and
   consumer key, with a distinct `?tenant=` suffix.
7. **An interrupted deploy can still land.** Stopping `sf project deploy start` locally doesn't cancel it on the
   server. Check with `sf project deploy report --use-most-recent -o <org>` before re-deploying.

Order of work:

1. Copy `force-app/` into the customer project and set `<contactEmail>`.
2. Confirm the org, then `sf project deploy start --source-dir force-app -o <org-alias> --wait 10`.
3. Tell the user the manual steps: Setup → API Catalog → MCP Servers → enable the **Data 360** server; the connecting
   user needs Data Cloud access in that org.
4. Retrieve `ExtlClntAppGlobalOauthSettings:Data_360_REST_glbloauth` into `/tmp/eca` and read `<consumerKey>`.
5. Add one entry per org to `~/.cursor/mcp.json` with the `url` + `auth.CLIENT_ID` format shown in the README.
6. Before the first connect, the user logs out of other Salesforce orgs in the default browser and logs in to the
   target org, then enables the server in Cursor Settings → MCP and approves the OAuth prompt.
7. Verify: the OAuth prompt was approved for the intended org, and the server lists its tools in Cursor.

After a sandbox refresh: check the app still exists, redeploy if it's missing, and copy the new consumer key into
`mcp.json`.

Rollback: deploy a `destructiveChanges.xml` listing all four types (policies, OAuth settings, global OAuth settings,
then the app) with an empty `package.xml`, and remove the `mcp.json` entry.

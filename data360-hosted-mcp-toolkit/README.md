# Data 360 hosted MCP toolkit

Connects Cursor to the Salesforce **hosted** Data 360 MCP server
(`api.salesforce.com/platform/mcp/v1/.../data/data360`). It contains the External Client App
(ECA) metadata that the server needs and the steps to enable it in an org. Cursor
authenticates per user through OAuth with PKCE, so no secret is stored anywhere.

For the older local-jar MCP with client credentials, see
`../data360-contextengine-toolkit/MCP_SETUP.md`.

## Contents

| Path | What it is |
|---|---|
| `force-app/main/default/externalClientApps/Data_360_REST.eca-meta.xml` | The app itself (label `Data 360 REST`, local distribution). |
| `force-app/main/default/extlClntAppOauthSettings/Data_360_REST_oauth.ecaOauth-meta.xml` | OAuth scopes: `MCP, RefreshToken` (shown as `mcp_api` + `refresh_token` in Setup). |
| `force-app/main/default/extlClntAppGlobalOauthSets/Data_360_REST_glbloauth.ecaGlblOauth-meta.xml` | The three Cursor callback URLs, PKCE required, consumer secret optional (Cursor is a public client), JWT-based tokens on. |
| `force-app/main/default/extlClntAppOauthPolicies/Data_360_REST_oauthPlcy.ecaOauthPlcy-meta.xml` | All users may self-authorize; refresh tokens last 365 days and rotate. |
| `AGENT_INSTRUCTIONS.md` | Hard rules and order of work to give an AI agent. |

## Quick start

1. Copy `force-app/` into the customer project and replace the placeholder `<contactEmail>` (`USER@example.com`) in
   `Data_360_REST.eca-meta.xml` to your own address.
2. Confirm the target org (`.sf/config.json` or `sf org list`), then deploy all four files
   together, once per org:

   ```bash
   sf project deploy start --source-dir force-app -o <org-alias> --wait 10
   ```

3. In each org (manual steps):
   - Setup → API Catalog → MCP Servers → enable the **Data 360** server.
   - The user who connects needs Data Cloud access in that org.

   Then fetch the consumer key with the CLI (no Setup clicks). Retrieve into `/tmp` so the
   org-generated key never lands in the project or git:

   ```bash
   sf project retrieve start --metadata "ExtlClntAppGlobalOauthSettings:Data_360_REST_glbloauth" \
     -o <org-alias> --target-metadata-dir /tmp/eca --unzip
   rg -o '<consumerKey>[^<]+' /tmp/eca
   ```
4. Add one entry per org to `~/.cursor/mcp.json`:

   ```json
   "data360-<customer>-prod": {
     "url": "https://api.salesforce.com/platform/mcp/v1/data/data360?tenant=<customer>",
     "auth": { "CLIENT_ID": "<consumer key from prod>" }
   },
   "data360-<customer>-sandbox": {
     "url": "https://api.salesforce.com/platform/mcp/v1/sandbox/data/data360?tenant=<customer>-sandbox",
     "auth": { "CLIENT_ID": "<consumer key from sandbox>" }
   }
   ```

   Production URLs have no `sandbox/` segment. The `?tenant=` suffix follows the existing
   entries and keeps two entries for the same server distinct.
5. Before the first connect, log out of other Salesforce orgs in the default browser and log in
   to the target org. Then enable the server in Cursor Settings → MCP and approve the OAuth
   prompt.

## Gotchas

- **An interrupted deploy can still land.** Stopping `sf project deploy start` locally does not
  cancel the server-side deploy. Run `sf project deploy report --use-most-recent -o <org>` to
  check. To remove a wrongly named app, deploy a `destructiveChanges.xml` that lists all four
  types (policies, OAuth settings, global OAuth settings, then the app) with an empty
  `package.xml`.
- **Connected Apps don't work.** The hosted MCP servers accept only External Client Apps.
- **`redirect_uri_mismatch` or `OAUTH_APPROVAL_ERROR_GENERIC`** means a Cursor callback URL is
  missing. All three in the global OAuth settings file are required.
- **After a sandbox refresh**, check that the app still exists and re-copy its consumer key
  into `mcp.json`. Redeploy if the app is missing.
- **`Property 'isDPopEnabled' not valid in version 66.0`** (2026-10-21, sandbox deploy). The
  global OAuth settings file no longer sets `isDPopEnabled`; add it back only when deploying at an
  API version that accepts it. The follow-on "enter an OAuth link" error on the OAuth settings file
  is a consequence of the same failure, not a separate problem.
- **Name clash with a client-credentials app.** This app is called `Data_360_REST`, the same name
  DevOps projects tend to use for their client-credentials app (`../data360-devops-toolkit/runbook/rest-auth.md`).
  If the org needs both, rename this one (e.g. `Data_360_Hosted_MCP`) in all four files and their
  `externalClientApplication` references before deploying.
- **Production deploys run Apex tests.** `NoTestRun` is refused in production, and a customer's
  failing tests then block this metadata-only deploy. Use `--test-level RunRelevantTests`, which
  runs none for these four files.

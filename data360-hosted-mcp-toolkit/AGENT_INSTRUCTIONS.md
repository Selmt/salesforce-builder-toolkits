# Agent instructions: Salesforce hosted MCP (2026-12-22)

Read [README.md](README.md), especially **Existing connections** and **Conflicting guidance**.
Use [AUTOMATION.md](AUTOMATION.md) for API checks. This is inbound hosted MCP, not a
client-credentials integration or an external MCP server for Agentforce to consume.

1. Identify the org, client, server and whether this is new or a migration. Confirm the project
   `target-org` in `.sf/config.json` and state the alias and username before org work. If missing,
   ask. Confirm proposed names, owner, users and permissions before creating or changing anything.
2. **Register the agent; do not deploy the legacy ECA.** Do not manually add `mcp_api`,
   edit the generated app, use Setup's private endpoints or assume metadata coverage means
   registration works. Preserve existing connections until a replacement is tested and approved.
3. Verify prerequisites, admin permissions and server activation. Have the admin register through
   Headless Toolkit → Secure → Agent Identity. Check the end-user permission set and a narrow
   assigned scope before use. For an already registered agent, follow [Tooling API scope assignment](AUTOMATION.md#scope-an-already-registered-agent-via-tooling-api).
   Verify the generated app's record ID, rules and binding. Do not silently replace an existing
   scope or treat an unassigned scope as protection. If blocked, do not broaden access.
4. For Cursor Desktop use local machine, Salesforce OAuth with PKCE and the actual redirect URI.
   Merge only the intended entry: exact server URL and registered consumer key as `auth.CLIENT_ID`.
   No secrets, tokens, config dumps or credentials in chat or git. Do not reuse one agent's key
   for another agent.
5. Have the user authorize in the correct org. Verify the server's tools and a permitted read
   in the intended data space. Report which checks ran and which remain. After a refresh,
   verify registration and reconnect; never automatically redeploy or delete an ECA.

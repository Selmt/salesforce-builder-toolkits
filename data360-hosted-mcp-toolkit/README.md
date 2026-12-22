# Salesforce hosted MCP: Cursor and Data 360

**Reviewed 2026-12-22.** For new hosted MCP connections, register the third-party agent in the
[Headless Toolkit App](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/setup-overview.html).
Salesforce creates the External Client App (ECA) with MCP access behind the scenes. Do not create
or edit that ECA yourself. Cursor Desktop still uses native OAuth with PKCE.

## Existing connections

- **Salesforce MCP Server and Metadata Grounding** already require registration. The
  [Headless 360 beta retires 2027-03-08](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/salesforce-mcp-server.html).
  Activate the GA Salesforce server, register the agent and change **both** URL and client ID.
  This is not a rename of the dedicated Data 360 server.
- **Other existing MCP-enabled ECAs** can continue on compatible servers during transition.
  Migrate before **2027-12-08**, the [technical cutoff](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/setup-overview.html).
  [Registration obligations](https://help.salesforce.com/s/articleView?id=005360285&language=en_US&type=1)
  can be earlier: for personal agents, check 2027-03-08 for purchases/renewals on or after
  2026-12-08, otherwise check renewal. Do not use the technical cutoff as a contractual deadline.
- Inventory the org, agent, owner, users and server URL. Register and test a separate entry
  before retiring the old one. After a sandbox refresh, recheck registration, scope, assignments,
  server and key. Never delete a working ECA as a migration step without approval.

## Prepare each org

Follow [Prepare Your Org](https://help.salesforce.com/s/articleView?id=platform.headless_toolkit_app_org_prep.htm&type=5).

1. In production verify usage-based billing, an active contract, Flex Credits and Digital Wallet.
   Developer Edition and sandboxes skip the Flex Credits/Wallet check. Confirm Data 360 is on
   in all cases. For Agent Tracing (Beta), enable tracing spans in Agent Observability.
2. Assign **Manage Headless Toolkit** to the registering admin (not assigned by default).
   This is different from the permission set that authorizes end users.
3. Setup → API Catalog → MCP Servers → Salesforce Servers: activate only the servers needed.
   Copy the URL from the server details, including any My Domain routing. If the tab is
   missing, ask Salesforce Support to check `MCPService_Permission`.
4. For Data 360, check the license, API v66.0+ and the user's access (View Data 360 for
   reads, Manage Data 360 for configuration). Check the intended data space separately.

## Register and scope

1. [Plan the agent](https://help.salesforce.com/s/articleView?id=platform.headless_toolkit_app_plan_agent.htm&type=5).
   Confirm a job-based name, accountable owner, intended users and required operations. Prepare
   a dedicated custom permission set for those users. In Agent Access, pre-create a scope:
   **Block most data access by default**, review exceptions and allow only required operations.
2. Headless Toolkit → Secure → Agent Identity → **Register an Agent**. Set the name and
   Managed By. For Cursor Desktop choose **On each user's local machine** → **With Salesforce
   (OAuth)**. Use the exact redirect URI sent by the client: `http://localhost:8787/callback`
   on recent versions, `cursor://anysphere.cursor-mcp/oauth/callback` on some older versions.
   Enter both if supported. For a hosted client use its provider's redirect and secret handling.
3. Select the user permission set. OAuth makes it optional, but omitting it allows org-wide
   self-authorization. Enterprise-Managed Authorization requires a configured IdP and a permission set.
4. Assign the scope. The permission set controls **who**; the scope limits **what** within
   the user's rights. It cannot grant missing permissions. If creating a scope inline, registration
   happens first: finish **Create and Apply** and verify the assignment before connecting.
   Without a scope the agent can use the user's full access.
5. Verify the owner, users and scope in [Agent Identity](https://help.salesforce.com/s/articleView?id=platform.headless_toolkit_app_register_third_party_agents.htm&type=5).
   Open **Consumer Key and Secret**, reauthenticate, and for a local client copy **only the
   consumer key**. Never put secrets, tokens or real org configuration in source control.

## Connect and verify

Merge the applicable entry into `mcpServers` in `~/.cursor/mcp.json`. Use the registered
agent's key for that org. The [Data 360 reference](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/data360-mcp.html)
gives these examples; prefer the exact URL shown in Setup.

```json
{
  "mcpServers": {
    "data360-prod": {
      "url": "https://api.salesforce.com/platform/mcp/v1/data/data360",
      "auth": { "CLIENT_ID": "<registered-agent-key-prod>" }
    },
    "data360-sandbox": {
      "url": "https://api.salesforce.com/platform/mcp/v1/data/sandbox/data360",
      "auth": { "CLIENT_ID": "<registered-agent-key-sandbox>" }
    }
  }
}
```

In [Cursor → Tools & MCP](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/cursor.html)
enable the entry and authorize in the intended org. For a redirect mismatch compare the actual
callback with the registered one. Verify Data 360 exposes `search`, `payload_examples` and
`execute`. Discover a read-only operation, inspect its example and list an authorized resource
in the expected data space. Verify restrictions with a safe out-of-scope read in a test org.
Tool discovery alone does not prove data access. Register other agents separately; copying
Cursor's client ID is not registration.

## Automation boundary (2026-12-22)

Use Setup for standard server activation and Headless Toolkit for registration and key retrieval.
For an already registered agent, [Tooling API v68.0 can create and assign a scope](AUTOMATION.md#scope-an-already-registered-agent-via-tooling-api).
Verify both the stored assignment and actual access through the registered client. The API
test covered configuration, not end-to-end provisioning or runtime enforcement.

## Conflicting guidance

- **Corrected 2026-12-22:** scope assignment does not require the app UI. The Salesforce
  `scoped-access` workflow and sandbox read-back confirmed `ScopedAccessAssignment` via
  Tooling API even when `ExternalAiAgentSetup` was unavailable through Metadata API.
  This does not establish a registration API.
- **Superseded 2026-12-08:** deploy four `Data_360_REST` files, add `mcp_api` manually,
  then retrieve a consumer key. The [legacy XML](legacy-eca/) is for comparison with existing
  deployments only. Neither a Connected App nor redeploying those files registers an agent.
- **Callbacks and routes:** three callback URLs are not universally required. The generic
  sandbox prefix in the Cursor guide differs from the product-specific Data 360 example.
  Use the actual client redirect and server URL, not a guessed path or a `?tenant=` routing trick.
- This change does not replace the separate client-credentials flow for non-agentic REST
  scripts or the older local JAR MCP setup.

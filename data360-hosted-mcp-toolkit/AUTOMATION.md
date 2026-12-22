# What can we automate? · 2026-12-22

**Partial automation.** The [hosted MCP setup guide](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/setup-overview.html)
says to register the agent in Headless Toolkit. It does not document an end-to-end registration
API. A working MCP connection can call Data 360 APIs; those calls do not provision the identity
used to connect. These checks are not a report of a deployment to a particular org.

## Read-only preflight

Use an authenticated Salesforce CLI in the confirmed project. Set `ORG` to its verified
`target-org` and `API_VERSION` to a version supported by that org. No default org fallback.

```bash
sf data query --target-org "${ORG:?confirm target-org}" \
  --query "SELECT Name, Label FROM PermissionSet WHERE Label = 'Manage Headless Toolkit'"
sf org list metadata-types --target-org "${ORG:?confirm target-org}" \
  --api-version "${API_VERSION:?set supported API version}" --json
```

- Use the permission set **Name** returned by the org, not a guessed API name. If the label
  isn't found, verify language, provisioning and permissions in Setup. Presence is not assignment.
- Check the successful `describeMetadata` response for `ExternalAiAgentSetup` and `ScopedAccess`.
  The [coverage report](https://developer.salesforce.com/docs/success/metadata-coverage-report/references/coverage-report)
  lists both for Metadata API and source tracking. The [ScopedAccess reference](https://developer.salesforce.com/docs/atlas.en-us.api_meta.meta/api_meta/meta_scopedaccess.htm)
  describes rules, not a full registration transaction. Check the release status for your version.
- Missing type or `INVALID_TYPE`? Record the org edition, version and permissions, then use
  the documented app flow. A failed describe is not evidence of an unsupported type.
  A positive result is not proof of create support, scope binding or usable OAuth credentials.
  Before adopting metadata automation, verify a documented schema and test in an approved
  sandbox: read back the owner, access assignments and scope, then verify a new OAuth connection.

## Permission sets

Standard `PermissionSet` metadata and `PermissionSetAssignment` are separate from registration.
After explicit approval, assign an existing set to the intended user with the CLI. Use the
admin set only for admins and a dedicated custom access set for agent users. Check existing
assignments first and rerun the query after a change.

```bash
sf data query --target-org "${ORG:?}" \
  --query "SELECT PermissionSet.Name FROM PermissionSetAssignment WHERE Assignee.Username = '<username>'"
```

```bash
# Write: only after confirming the org, permission set and recipient.
sf org assign permset --target-org "${ORG:?}" --name "${PERMSET_API_NAME:?}" \
  --on-behalf-of "${APPROVED_USERNAME:?}"
```

Assigning a permission set to a user does **not** select it on the agent. If registration
fails with `SetupEntityAccess` / `MANAGED_INSTALLED`, check whether the selected access set
is packaged. Try an approved, locally created custom set rather than dropping the restriction.

## Keep these steps with the admin

- **Standard server:** use [Setup → API Catalog → MCP Servers](https://help.salesforce.com/s/articleView?id=platform.headless_toolkit_app_org_prep.htm&type=5).
  A custom `McpServerDefinition` is not evidence of a standard server activation API.
  `sf agent mcp create` configures an external server for an agent, the opposite direction.
- **Identity and scope:** [register and apply the scope](https://help.salesforce.com/s/articleView?id=platform.headless_toolkit_app_register_third_party_agents.htm&type=5)
  in Headless Toolkit. No supported public Connect REST registration or scope-assignment
  operation was verified. Do not script browser-internal Setup requests.
- **Credentials:** [reauthenticate in Agent Identity](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/client-connection-overview.html)
  to copy the key. Client configuration can be templated locally, but the user's OAuth
  authorization and verification are still required. A Salesforce CLI login is not that grant.

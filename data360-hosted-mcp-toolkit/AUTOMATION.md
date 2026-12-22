# What can we automate? · 2026-12-22

**Partial automation.** The [hosted MCP setup guide](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/setup-overview.html)
says to register the agent in Headless Toolkit. It does not document an end-to-end registration
API. **After registration**, a sandbox test verified that Tooling API v68.0 can create a
scope and assign it to the agent's generated External Client App (ECA). This is independent
of whether Metadata API exposes `ExternalAiAgentSetup`.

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

## Scope an already registered agent via Tooling API

**Verified 2026-12-22** using Salesforce's hosted `scoped-access` workflow and live
v68.0 API responses. Both creates returned HTTP 201 with `success: true`. Read-back
confirmed one assignment and zero rules. In the same sandbox `ExternalAiAgentSetup`
still returned `INVALID_TYPE` after admin permission assignment and agent registration.
This test did not verify OAuth enforcement, Data 360 restrictions or registration by API.

Use a human admin session with permission to manage agent identities, not the agent's
own session. Confirm the org, scope label, developer name, rules and exact target app
before writing. Run SOQL as the `q` parameter on `GET /services/data/v68.0/tooling/query`
except for the **Data API** lookup below. Substitute verified values, not literal placeholders.

1. List scopes. Stop on an error. Do not overwrite a matching scope or assume its rules.

   ```sql
   SELECT Id, DeveloperName, MasterLabel FROM ScopedAccess ORDER BY DeveloperName
   ```

2. Resolve the registered agent's ECA via **Data API** `GET /services/data/v68.0/query`.
   Require exactly one match. Use its **record Id**, not the OAuth consumer key, agent
   user ID or permission set ID. For a dedicated access set, cross-check that its
   `SetupEntityAccess` row for `ExternalClientApplication` points to the same Id.

   ```sql
   SELECT Id, DeveloperName, MasterLabel FROM ExternalClientApplication
   WHERE MasterLabel = '<AGENT_LABEL>'
   ```

3. Check for a binding before creating a scope and again before assigning it. If the
   intended scope is already bound, verify it instead of repeating the write. Stop for
   approval if another scope is bound: unassigning it removes the restriction.

   ```sql
   SELECT Id, ScopedAccessId, PrincipalId FROM ScopedAccessAssignment
   WHERE PrincipalId = '<ECA_RECORD_ID>'
   ```

4. For a new scope, `POST /services/data/v68.0/tooling/sobjects/ScopedAccess`:

   ```json
   {"MasterLabel":"<SCOPE_LABEL>","DeveloperName":"<SCOPE_API_NAME>"}
   ```

   Check `success` and read `GET /services/data/v68.0/tooling/sobjects/ScopedAccess/<SCOPE_ID>`
   using the returned `id`. Verify both names and the full rule list before binding.

   ```sql
   SELECT Id, Effect, Action, Resource, Component FROM ScopedAccessRule
   WHERE ParentId = '<SCOPE_ID>'
   ```

   For a default-deny test with no object exceptions, expect **zero rules**. Stop on
   unexpected rules. Salesforce's workflow says governed objects are denied without an
   Allow **once assigned**; do not add a wildcard Deny. An unassigned scope does nothing.

5. `POST /services/data/v68.0/tooling/sobjects/ScopedAccessAssignment`:

   ```json
   {"ScopedAccessId":"<SCOPE_ID>","PrincipalId":"<ECA_RECORD_ID>"}
   ```

   Check `success`. Repeat step 3 and require exactly one row with both expected IDs.
   Reverse the filter to `WHERE ScopedAccessId = '<SCOPE_ID>'` to verify the intended
   apps only, then recheck the rules. After an ambiguous response read back before retrying.
   If the assignment is missing, the agent is still unscoped. If Salesforce rejects an
   agent-context write, stop and hand off to a human admin.

6. Verify effective access separately through the registered agent's OAuth session.
   In a sandbox, compare a harmless read of a known governed object with the same user's
   baseline. An admin read-back alone cannot prove enforcement. Do not infer a blanket
   block on Setup, Data 360 or data spaces: Data 360 scoping requires separate enablement,
   and no data space rules does not restrict data spaces.

## Keep these steps with the admin

- **Standard server:** use [Setup → API Catalog → MCP Servers](https://help.salesforce.com/s/articleView?id=platform.headless_toolkit_app_org_prep.htm&type=5).
  A custom `McpServerDefinition` is not evidence of a standard server activation API.
  `sf agent mcp create` configures an external server for an agent, the opposite direction.
- **Identity:** [register in Headless Toolkit](https://help.salesforce.com/s/articleView?id=platform.headless_toolkit_app_register_third_party_agents.htm&type=5).
  Prefer assigning a pre-created scope during registration to avoid an unscoped interval.
  Do not script browser-internal Setup requests or edit the generated ECA.
- **Credentials:** [reauthenticate in Agent Identity](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/client-connection-overview.html)
  to copy the key. Client configuration can be templated locally, but the user's OAuth
  authorization and verification are still required. A Salesforce CLI login is not that grant.

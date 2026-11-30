# 15. Service-agent messaging deployment and handoff

Found: Oct 2026 (parallel clone of a live production service agent).

## Rule

- Clone the complete messaging route, not only the Agent Script: agent, availability Flow, outbound
  Omni-Channel Flow, session-handler Flow, queue, queue routing configuration, messaging channel and
  Embedded Service deployment.
- Give every test component a new API name. Keep the live route unchanged, record an inventory and
  prepare a reverse-order teardown.
- Read back Flow and channel status after deployment. Source metadata that says `Active` doesn't
  prove that the target org activated it.
- Create a new Embedded Service deployment in Setup before retrieving it into source control. Setup
  creates the required Experience network and ESW site.
- Configure a finite Omni push timeout and re-check agent availability in the outbound routing Flow
  immediately before `routeWork`.

## Why

### An inactive Flow looks like a broken Agent Script action

In one production org, metadata-deployed Flows containing `<status>Active</status>` landed as Draft.
Agent validation passed, but publishing failed:

> Validation failed for action(s) 'X' due to invalid attribute value for 'target'. There was a
> problem with your invocable action 'FlowName'. To fix, ensure the action is active and the input
> parameters are valid.

The action declaration wasn't the problem. The target Flow was inactive.

### A copied deployment doesn't create its network

Existing `EmbeddedServiceConfig` and `CustomSite` metadata was retrievable, but creating a new
deployment from copied XML failed with:

> This field requires the site type ChatterNetworkPicasso.

and:

> In field: Name - no Network named `<name>` found

Setup creates that dependency graph. Treat the Setup-created deployment as the source, then retrieve
and version it.

### Messaging options and activation need target-org checks

A channel dry run failed when both queue indicators were enabled:

> You can't enable Queue Position and Estimated Wait Time options at the same time. Select only one
> option.

The newly deployed channel was also inactive even though its metadata deployed successfully.

### Handoff latency can be Omni routing, not the AI agent

`@utils.escalate` hands control to the configured `connection messaging`; it doesn't guarantee that a
human accepts the work. In the observed live route, the queue routing configuration had no
`pushTimeout`. Work could remain offered to a nonresponsive agent for several minutes after the AI
agent left the conversation.

A timeout is a business decision, not a universal constant. For the test clone, 45 seconds was
configured to make unanswered work eligible for rerouting without changing live traffic. That
timeout still required a real-surface test after the Embedded Service deployment existed.

## How

### Build an isolated route

Use new API names for all mutable components:

```text
Support_Agent_Test
Support_Agent_Test_Queue
Support_Agent_Test_Routing
Support_Agent_Test_Check_Availability
Support_Agent_Test_Transfer
Support_Agent_Test_Session_Handler
Support_Agent_Test_Channel
```

Reusing read-only assets such as an approved knowledge library or message definition is safe only
after confirming that the clone can't modify them.

Separate interaction reporting from issue creation. Record a lightweight outcome on every messaging
session (for example self-served, order answered, online transfer or offline follow-up), but create a
Case only when the user reports an actionable issue or requests follow-up. Gate Case creation with
the deterministic action-output pattern in lesson 02; don't use one Case per greeting or successful
knowledge answer.

Set a queue-routing timeout appropriate to staffing and service-level objectives:

```xml
<QueueRoutingConfig xmlns="http://soap.sforce.com/2006/04/metadata">
    <capacityType>INHERITED</capacityType>
    <capacityWeight>1.0</capacityWeight>
    <pushTimeout>45</pushTimeout>
    <routingModel>LEAST_ACTIVE</routingModel>
    <routingPriority>1</routingPriority>
</QueueRoutingConfig>
```

In the outbound Omni-Channel Flow:

1. Receive the messaging-session record id.
2. Call `checkAvailabilityForRouting` for the clone queue.
3. Call `routeWork` only when `onlineAgentsCount > 0`.
4. Define the offline path before the agent calls `@utils.escalate`; for example, keep the AI agent in
   control or collect follow-up details. Don't create a routing record that nobody can accept, and
   don't assume that a routing Flow ending without `routeWork` automatically returns control to AI.

An availability check earlier in the conversation can be stale by the time the user confirms a
transfer. Keep it for conversational guidance, but make the routing Flow's check authoritative.

### Verify activation before publishing

Query Flow versions through the Tooling API:

```sql
SELECT Id, Definition.DeveloperName, VersionNumber, Status
FROM Flow
WHERE Definition.DeveloperName IN ('<AvailabilityFlow>', '<TransferFlow>', '<SessionHandlerFlow>')
```

Activate Draft versions in Setup. In the Oct 2026 production build, this Tooling API patch was also a
successful workaround:

```http
PATCH /services/data/vXX.X/tooling/sobjects/FlowDefinition/<FLOW_DEFINITION_ID>
Content-Type: application/json

{"Metadata":{"activeVersionNumber":1}}
```

Read back `Flow.Status = 'Active'` before agent publish. If the same target error remains, then compare
the action's declared inputs and outputs with the active Flow schema.

### Create and publish the messaging surface

1. Deploy the queue, queue routing configuration, active Flows, agent and messaging channel.
2. Enable **either** Queue Position **or** Estimated Wait Time on the channel.
3. In Setup, create a new **Messaging for In-App and Web** Embedded Service deployment and select the
   new channel. This creates the Experience network and ESW site.
4. Publish the Embedded Service deployment.
5. Retrieve the deployment, site and related metadata into source control.
6. Read back that the messaging channel and deployment are active.

## Verification and teardown

- Run a self-service turn and confirm no case or human work item is created.
- Run an online handoff and confirm a `PendingServiceRouting` record is created for the clone queue.
- Let the first human offer expire and confirm rerouting follows the configured push timeout.
- Run an offline handoff and confirm the designed fallback instead of an abandoned chat.
- Confirm the live agent, Flows, queue, channel and deployment have unchanged `LastModifiedDate`
  values.
- Keep an inventory with metadata type, API name and dependency order.
- Teardown in reverse order: deployment/site/network, channel, active agent, Flows, permissions and
  fields, routing configuration, queue. Agent developer names can remain reserved after deletion
  (lesson 05).

## Conflicting guidance

- **Does `<status>Active</status>` activate a deployed Flow?** It normally expresses the desired
  state, but the tested Oct 2026 production org created Draft versions. Always read back the target
  org; use Setup or the tested Tooling API workaround only when activation didn't occur.
- **Can Embedded Service metadata be deployed?** Existing deployment metadata can be retrieved and
  deployed. The observed failure was specifically a from-scratch clone without the required
  Setup-created network/site, not proof that all Embedded Service metadata deployment is unsupported.

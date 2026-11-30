# 04 — Flows and controlled test sends

## Activation-triggered send Flow
Start element (see `templates/send_flow_activation_hydration_probe.flow`):

```xml
<start>
  <activation>{ACTIVATION_ID_18}</activation>
  <activationDef>{ACTIVATION_DEVELOPER_NAME}</activationDef>   <!-- e.g. <Segment>_Act<timestamp>, from the activation GET -->
  <dataGraph>{OPTIONAL_GRAPH}</dataGraph>
  <entryType>Always</entryType>
  <object>{SEGMENT_ROOT_DMO}</object>                          <!-- must be the segment-on object -->
  <triggerType>Activation</triggerType>
</start>
```

- Deploy with `--metadata-dir` and package `<version>68.0</version>` (66.0 rejects `activationDef`).
- `sendEmailMessage` inputs: `contentId` = `<space>--<space api>.sfdc_cms__email--<contentKey>`, `senderId`,
  `communicationSubscriptionId`, `commSubscriptionChannelTypeId`, click/open tracking. Copy them from a working Flow.
- `entryType Always` re-sends on every publish while active.

## One-recipient test procedure
1. Segment filtered to the test person/account, NoRefresh.
2. Activation created; **publish once with no active Flow** on the segment root
   (`FlowDefinitionView WHERE IsActive = true AND TriggerType = 'Activation'`).
3. Check the audience row (`AAL_<target>__dlm`): one row, test email.
4. Deploy the send Flow Active with a guard decision on the exact test key (`$Record.ssot__Id__c` or the composite key).
5. Publish the segment; poll the send log (below) in short polls (< 5 min per command).
6. **Deactivate**: Tooling `PATCH tooling/sobjects/FlowDefinition/<300 id>` `{"Metadata":{"activeVersionNumber":null}}`;
   confirm `IsActive = false`.

## Send log

```sql
SELECT "ssot__EngagementDateTm__c","ssot__EngagementChannelActionId__c","ssot__EmailRecipientSendStatus__c",
       "ssot__IndividualId__c","ssot__SendtimeEmailAddress__c","ssot__BulkEmailMessageId__c","ssot__FlowElementRunId__c"
FROM "ssot__EmailEngagement__dlm" WHERE "ssot__EmailName__c" = '<email title>'
```

- `ssot__FlowElementRunId__c` ends with the Send Email element name — name elements per branch
  (`Send_Email_Graph_Hydrated` / `Send_Email_Graph_Not_Hydrated`) to read which branch ran.
- Filtering `ssot__EngagementDateTm__c >= '<iso string>'` can miss rows; use `TIMESTAMP '…'` or filter by email name.
- Flow run log: `ssot__FlowRun__dlm` (batch-loaded, lags).

## Measuring Data Graph hydration
Decision `$Record.ssot__Id__c` IsNull = false → "hydrated" branch; default → "not hydrated"; a Wait or a send on each
branch so element counters / the send log show the result. Add a long Wait (≥ 30 min) before the decision when testing
graph timing.

**Graph nodes below the root are lists: test them with a Container + Count condition.** This is how Flow Builder
writes it (retail production org, October 2026). A flat path such as
`$Record.<Node>__dlm.<Field>__c IsNull false` deploys without error but does not evaluate a list, so its result means
nothing:

```xml
<conditions>
    <aggregationOperator>Count</aggregationOperator>
    <conditionLogic>and</conditionLogic>
    <conditionType>Container</conditionType>
    <conditions>                                   <!-- filter on the list items, field name without path -->
        <leftValueReference>{FIELD}__c</leftValueReference>
        <operator>IsNull</operator>
        <rightValue><booleanValue>false</booleanValue></rightValue>
    </conditions>
    <leftValueReference>$Record.{NODE}__dlm.{CHILD_NODE}__dlm</leftValueReference>   <!-- the list -->
    <operator>GreaterThanOrEqualTo</operator>
    <rightValue><numberValue>1.0</numberValue></rightValue>
</conditions>
```

Root fields (`$Record.{FIELD}__c`) stay plain conditions. Give every inner condition a value; Builder saves an inner
condition without a right-hand side, which leaves the Count incomplete.

## No-send hydration probe for a segment-triggered Flow
Tested as a Draft deploy (retail production org, October 2026): segment on `ssot__Individual__dlm` with one test
person (`TextComparison` `in` on `ssot__Id__c`, `NoRefresh`, unpublished), Flow with
`<triggerType>Segment</triggerType>`, `<segment>{1sg id}</segment>`, `<object>ssot__Individual__dlm</object>`,
`<dataGraph>{graph rooted on Individual}</dataGraph>`, a 30-minute Wait, then one decision per graph level
(root fields, member list, tier list) with a Wait-only RESULT element per outcome. No `actionCalls`, so it cannot send.
`<status>Draft</status>` deploys and stays inactive; every save (Builder or deploy) gives the draft a new `301` id.
Publish the segment after the test person exists, activate, read the RESULT counts (Flow → Version Occurrences or
`ssot__FlowRun__dlm`), then deactivate. Whether the graph hydrates at runtime on an Individual segment is still to be
confirmed (gap D2).

## Form-Triggered Flow
- Start: `<form>{space}--{space api}.sfdc_cms__form--{contentKey}</form>`, `<triggerType>FormSubmissionEvent</triggerType>`.
- First version can be created by Metadata deploy; later versions only by Tooling (`runbook/03`).

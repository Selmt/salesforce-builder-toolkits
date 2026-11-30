# 14. Access to the Agentforce Optimization dashboards

Found: Oct 2026, giving business admins access to Observe & Optimize (Sessions & Intents, Agentforce
Analytics / Optimization dashboards) in a production org. Sources: Help article
[Set up Agentforce Analytics](https://help.salesforce.com/s/articleView?id=ai.generative_ai_agent_analytics_setup.htm&type=5),
Salesforce support (Oct 2026), and a working
assignment in a customer org.

## Rule

A user needs all three permission sets below. The System Administrator profile is **not** enough on
its own, because the dashboards are Tableau Next dashboards and need the Tableau Next licence.

| Label | API name | Licence it consumes |
|---|---|---|
| Access Agentforce Optimization | `AgentforceInteractionExplorer` | Salesforce (none extra) |
| Data Cloud User | `GenieUserEnhancedSecurity` | Data Cloud |
| Tableau Next Limited Consumer | `TableauNextLimitedViewer` | Tableau Next Limited Consumer (assigned automatically with the permission set) |

Org prerequisite (one-off, already done if anyone can see the dashboards): Setup → Einstein Audit,
Analytics, and Monitoring Setup → Agentforce Session Tracing and Agentforce Optimization turned on,
then 1–2 hours for provisioning.

## Why

- Two System Administrators: one could open the dashboards, one couldn't. Neither had the
  Optimization permission set assigned directly; the difference was the **Tableau Next Limited
  Consumer** permission set licence, which only the working user had.
- Support threads where non-admins see an empty Sessions & Intents page usually end with these same
  three permission sets. Creating extra Data 360 tags or access policies does not help.

## How

Confirm the target org first, then check seats and assign:

```bash
sf data query -o <ORG_ALIAS> -q "SELECT MasterLabel, TotalLicenses, UsedLicenses FROM PermissionSetLicense WHERE MasterLabel IN ('Tableau Next Limited Consumer','Data Cloud')"

sf org assign permset -o <ORG_ALIAS> -b user@example.com \
  -n AgentforceInteractionExplorer -n GenieUserEnhancedSecurity -n TableauNextLimitedViewer
```

A "Duplicate PermissionSetAssignment" failure for one of them means the user already had it; the
others are still assigned (the command reports partial success). Read back:

```bash
sf data query -o <ORG_ALIAS> -q "SELECT PermissionSet.Label FROM PermissionSetAssignment WHERE Assignee.Username='user@example.com' AND PermissionSet.Name IN ('AgentforceInteractionExplorer','GenieUserEnhancedSecurity','TableauNextLimitedViewer')"
```

Ask the user to log out and back in. To compare with a user who already has access, list both users'
`PermissionSetLicenseAssign` records; the missing licence is usually the answer.

Read-only viewers (for example leaders who should see Observe & Optimize but not Build in Agentforce
Studio) was still an open question in a support case in Oct 2026; not covered by this lesson.

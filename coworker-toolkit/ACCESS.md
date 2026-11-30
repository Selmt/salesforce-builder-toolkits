# Access: who can use Coworker, a custom sales agent, and the data behind them

An employee sales assistant on Data 360 needs several independent layers of access. Each layer fails
with a different symptom, and admins often pass checks that end users fail, so test every layer with a
real non-admin user. Findings from a pharma org and a medtech sales org, October 2026, checked against field reports on 17 October 2026.

| Layer | What grants it | Symptom when missing |
|---|---|---|
| 1. Coworker itself | Permission set licence `AISearchUserPsl` + permission set group `Access_Ai_Search`; the support also lists the Unmetered PSL and a permission set with the unmetered permission (layer 6) (2026-10-12) | "You don't have access to Agentforce Coworker. The Agentforce Coworker permission set group isn't assigned to your user." In setup: "One of the following permission set is missing: AISearchUser, SentOS_Agent_Access" |
| 2. A custom employee agent | A permission set with `agentAccesses` and `classAccesses` | The agent is missing from the panel's picker, or an action fails with insufficient access |
| 3. Data 360 data used by Apex actions | A Data Cloud permission set, for example Data Cloud User | Actions return nothing or a Data 360 permission error |
| 4. Data Q&A agent (fallback for open data questions) | Agent access to `DataQnAAgent` + a Data Cloud permission set | Hand-off to Data Q&A fails |
| 5. CRM field-level security | Profiles / permission sets of the user | One action fails only for reps ("field not readable") |
| 6. Unmetered usage (billing; the Coworker product team says every Coworker user needs it: 2026-10-16) | Unmetered User-Based AI licence + permission | Usage is billed against Flex Credits |

## 1. Coworker access: one label, two components

Two different components carry the same label **Agentforce Coworker User**:

| Component | API name | What it grants |
|---|---|---|
| Permission set (standard, licence-tied) | `AISearchUser` | The Coworker feature permission; needs the `Agentforce Coworker` permission set licence (`AISearchUserPsl`) |
| Permission set group (managed, namespace `AiSearch`) | `Access_Ai_Search` | `AISearchUser` **plus** `SentOS_Agent_Access` ("Search Agent Access") |

`SentOS_Agent_Access` grants access to the agent behind Coworker: BotDefinition `SearchAgent`
("Search Agent", type `InternalCopilot`). In the pharma org nobody had it assigned directly; it reached
users only through the group.

**Trap:** a user with the licence and the *permission set* looks correctly set up but still gets the
error above. Assign the **permission set group** to every non-admin Coworker user:
Setup → Users → user → **Permission Set Group Assignments** → add **Agentforce Coworker User**, then log
out and back in.

```bash
sf data create record -o <org> -s PermissionSetAssignment \
  -v "AssigneeId=<userId> PermissionSetGroupId=<id of Access_Ai_Search>"
```

- The `Agentforce Coworker` licence is added automatically when the group is assigned and removed when
  the last permission set that needs it is unassigned (verified through the API, October 2026).
- **Admins may work without the group.** Users with Customize Application and Manage Users opened
  Coworker without `SentOS_Agent_Access`, so the gap surfaced only with the first true end user. This is
  inferred from comparing profiles, not confirmed in documentation. Never accept an admin test as proof.
- If a correctly assigned group disappears, read the Setup Audit Trail: in the pharma org a delegated
  admin had unassigned the group five minutes after assigning it.

**Full set confirmed by the support** (2026-10-12): the
`AISearchUser` permission set licence, the `Access_Ai_Search` group, the Unmetered User-Based AI
permission set licence, and a permission set with the unmetered permission (section 6). When one is
missing, Coworker setup reports `One of the following permission set is missing: AISearchUser,
SentOS_Agent_Access`.

**A customer copy of `AISearchUser` breaks setup.** If the org has a customer-made copy of the
`AISearchUser` permission set, Coworker setup fails even when every component is assigned. Fix:
rename the copy's API name. (
2026-10-15).

**Winter '27 push auto-enabled `AISearchUser` for all permission set groups.** The 10 October 2026
platform push did this, according to a Salesforce support (2026-10-13). When
permission set group contents look different after that date, check this first.

```sql
-- Look for a cloned AISearchUser permission set
SELECT Id, Name, Label, NamespacePrefix FROM PermissionSet WHERE Name LIKE '%AISearchUser%' OR Label LIKE '%Coworker%'
```

## 2. Custom employee agent access

An employee agent (`AgentforceEmployeeAgent`) runs as the logged-in user, so each user needs:

- **Agent access:** `agentAccesses` with the agent's developer name.
- **Apex class access** for every class the agent can reach: each invocable action class, shared
  utility classes they call, and any class used by rendered views (custom Lightning types or LWC
  renderers that call Apex). A missing utility class fails only at runtime, only for non-admins.
- The org's standard Agentforce user permission set for employee agents, as required by its edition.
- **Data access** for actions that query Data 360 (layer 3).

Template: `templates/permissionsets/Sales_Assistant_Access.permissionset-meta.xml`. Keep one class
access entry per class and add new classes in the same commit as the action.

## 3. Data 360 access for Apex actions

Apex that queries Data 360 (`ConnectApi.CdpQuery`, `sfsqlquery`) runs as the user, so the user needs a
Data Cloud permission set; the medtech sales org used Data Cloud User (`GenieUserEnhancedSecurity`) or a
custom copy of a Data Cloud architect permission set.

Data 360 queries do **not** apply CRM sharing. Without data governance policies a rep can query figures
for accounts they cannot open in CRM. To make Data 360 respect territory and role access, use
`../data360-governance-toolkit/`.

## 4. Data Q&A agent as a fallback

The Data Q&A agent (developer name `DataQnAAgent`) answers open data questions the curated actions do
not cover. Users need agent access to it and a Data Cloud permission set; it worked for non-admin reps
once both were assigned (October 2026). Template:
`templates/permissionsets/Data_QnA_Agent_Access.permissionset-meta.xml`. Its answers improve a lot with
semantic enrichments: see `../data360-semantic-enrichments-toolkit/`. How to route to it from Agent
Script is covered in `../agentforce-toolkit/lessons/`.

## 5. Field-level security and testing as a user

- An action that reads a field the rep's profile cannot see fails for reps and works for admins
  (one example: `Opportunity.LastStageChangeInDays`). Run every action at least once as each persona.
- Agentforce Builder fails with `ToolingConnectionException` for non-admin users. Edit in Builder as an
  admin, and test as personas in the Agentforce panel via Setup → Users → **Login**.
- Previewing the *published* agent from the sf CLI fails with "Invalid user ID provided on start
  session" (October 2026). Use the panel in the org, or
  `sf agent preview --authoring-bundle <name> --use-live-actions` for the local bundle.

## 6. Unmetered User-Based AI

Without it, Coworker and agent usage is metered against Flex Credits. Unmetered usage also assumes the
user has a qualifying entitlement (Agentforce 1 edition, or Agentforce for Sales, Service or
Industries); confirm against the contract.

Required in every case: the permission set licence **Unmetered User-Based AI**
(`UnmeteredUserBasedAIPsl`) and the system permission **Unmetered User Based AI**
(`PermissionsUnmeteredUserBasedAI`) on an assigned permission set. The org permission
`UnmeteredUserBasedAIPlatform` must be enabled for the licence to appear.

**Every Coworker user needs it.** The Coworker product team: every user with the `AISearchUser` permission set
licence also needs the Unmetered permission set licence; the public setup guide omits `AISearchUser`
(2026-10-16). Users
who have only `UnmeteredUserBasedAnalytics` are still metered for Coworker (2026-10-16).

**Path A, check this first (verified in a pharma org, October 2026):** assign the standard permission
set **Manage Unmetered Sales Management Users** (`ManageUnmeteredSalesManagementUsers`). It was the only
assignable permission set on that licence, and the licence was added automatically on assignment.
Confirmed in field reports: the label was agreed in March 2026 (2026-03-03), and an
engineer's test in June 2026 showed the `UP:UnmeteredUserBasedAI` flag in the user context after
assigning it (2026-06-08).

```bash
sf data query -o <org> -q "SELECT Id, Name, Label FROM PermissionSet WHERE PermissionsUnmeteredUserBasedAI = true"
sf data create record -o <org> -s PermissionSetAssignment -v "AssigneeId=<userId> PermissionSetId=<psId>"
```

**Path B, fallback when no standard permission set exists:** create a custom permission set on the
Unmetered User Based AI licence, enable `PermissionsUnmeteredUserBasedAI` on it, then assign the licence
and the permission set to each user. A permission set on the licence does nothing until that system
permission is ticked.

Proof that it works is runtime, not configuration: a new usage event for that user whose user context
contains `UnmeteredUserBasedAI`. Configuration alone does not prove unmetering.

**Known bug: unmetered Coworker users billed anyway.** usage records show
`IsMetered = FALSE` but `IsBillable = TRUE` for correctly unmetered Coworker users; credit adjustments
were granted (2026-10-16). So the
`UnmeteredUserBasedAI` flag proves the user is set up, not that the bill is right. If consumption
looks wrong, check `IsBillable` as well and reference the bug.

### Conflicting guidance: which unmetered path

| Source | Path |
|---|---|
| Pharma org, verified 17 October 2026 | Assign the standard permission set `ManageUnmeteredSalesManagementUsers`; the licence is added automatically. |
| Example, August 2026 | Create a custom permission set on the licence with `PermissionsUnmeteredUserBasedAI`, and assign licence plus permission set. |

**Recommendation:** query for a permission set with `PermissionsUnmeteredUserBasedAI = true` first and
use the standard one if it exists (newer, live-tested, less to maintain). Fall back to the custom
permission set when the org has none, which may happen in orgs provisioned earlier or on a different
licence version. The standard permission set is now also confirmed by field reports (section 6).

### Conflicting guidance: is Unmetered part of Coworker access?

| Source | Position |
|---|---|
| This file until October 2026 (superseded) | Unmetered User-Based AI is billing, not access; without it usage is simply metered. |
| Salesforce support (2026-10-12) and the Coworker product team (2026-10-16) | The Unmetered PSL and a permission set with the unmetered permission belong to the Coworker set-up; every user with the `AISearchUser` PSL also needs the Unmetered PSL. |

**Recommendation:** assign Unmetered to every Coworker user as part of access set-up. Neither source
says Coworker refuses to open without it; the documented symptom is still billing, so verify in your
org whether setup checks it.

### Conflicting guidance: can the group be assigned before setup? (added 2026-11-06)

| Source | Position |
|---|---|
| Section 1 and GOTCHAS "Access" (support, 2026-10-12) | Assign all four parts, including the `Access_Ai_Search` group, so setup does not report a missing permission set. |
| manufacturer sandbox, 2026-11-06 (own run) | In an org where Coworker was never turned on, the `AiSearch` group `Access_Ai_Search` and the `SearchAgent` bot **do not exist yet**. Setup succeeded with only the two licences (`AISearchAdminPsl`, `AISearchUserPsl`), the permission sets `AISearchAdmin` and `AISearchUser`, the Unmetered PSL and `ManageUnmeteredSalesManagementUsers` assigned to the admin. Setup installed the group and created `SearchAgent` (`InternalCopilot`); the group was assigned afterwards. |

**Recommendation:** for a first-time setup, assign the admin the licences and permission sets, run setup,
then assign the group (to the admin and to every user). The support's "assign all four" applies to orgs where
the group already exists, for example a re-run after a failed setup.

## 7. Turning Coworker on (setup page behaviour, added 2026-11-06)

Setup → Agentforce Coworker (also reached from Enhanced Knowledge Settings → "Configure Coworker"):

1. **Get Started** only expands the checklist (Turn on Agentforce Studio, Verifying Agentforce setup, Set up search
   methods, Create Agentforce Coworker Agent, Connect to Salesforce CRM). It may show ticks and "Progress: 60%",
   but nothing is created: no audit-trail entry, no `SearchAgent`, and after a reload the page is back at
   Get Started.
2. The **toggle** to the right of "Turn on Agentforce Coworker" starts the real setup. Confirm "Turn on Agentforce
   Coworker?" → **Turn On**. All five steps went to Success within about a minute; the page badge kept saying
   "In Progress" afterwards.
3. Check: `SELECT DeveloperName, Type FROM BotDefinition` shows `SearchAgent` / `InternalCopilot`, and
   `SELECT Id FROM PermissionSetGroup WHERE DeveloperName = 'Access_Ai_Search'` returns the group.

Enterprise Knowledge (Setup → Enhanced Knowledge Settings → Set Up Enterprise Knowledge) requires this as
step 1; its step 2 toggle "Turn on Enterprise Knowledge" then works the same way (toggle → Turn On).

## Diagnostic queries

```sql
-- Does the user have the Coworker group?
SELECT Id, PermissionSetGroup.DeveloperName FROM PermissionSetAssignment
WHERE AssigneeId = '<userId>' AND PermissionSetGroup.DeveloperName = 'Access_Ai_Search'

-- Which permission sets reach the Search Agent bot?
SELECT Parent.Name FROM SetupEntityAccess
WHERE SetupEntityId IN (SELECT Id FROM BotDefinition WHERE DeveloperName = 'SearchAgent')

-- Who is unmetered?
SELECT Assignee.Name, PermissionSet.Name FROM PermissionSetAssignment
WHERE PermissionSet.PermissionsUnmeteredUserBasedAI = true

-- Licence capacity
SELECT DeveloperName, MasterLabel, TotalLicenses, UsedLicenses FROM PermissionSetLicense
WHERE DeveloperName IN ('AISearchUserPsl', 'UnmeteredUserBasedAIPsl')

-- What changed recently? Filter Display client-side; it cannot be filtered in SOQL.
SELECT Action, Display, CreatedDate, CreatedBy.Name FROM SetupAuditTrail
WHERE CreatedDate = LAST_N_DAYS:7 ORDER BY CreatedDate DESC
```

If the semi-join on `BotDefinition` is rejected, query the bot id first
(`SELECT Id FROM BotDefinition WHERE DeveloperName = 'SearchAgent'`) and filter on it.

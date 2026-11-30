# Coworker toolkit

Reusable learnings for Agentforce Coworker and employee sales assistants on Data 360: who needs which
access, how to open the Data 360 CRM connector to the objects you need, how to create CRM streams by
API, where Coworker fits next to a custom sales agent, how to map CRM objects for sales use cases, and a
demo and test checklist. Collected from a medtech sales org, a pharma org and a manufacturing org between
May and October 2026; customer specifics removed.

## Contents

| Path | What it is |
|---|---|
| `AGENT_INSTRUCTIONS.md` | Hard rules and order of work to give an AI agent |
| `GOTCHAS.md` | Every failure met so far (access, connector permission set, streams, data model, search index), with the fix |
| `ACCESS.md` | Coworker access (permission set vs permission set group with the same label), custom agent access, Data 360 and Data Q&A access, field-level security, Unmetered User-Based AI, diagnostic SOQL |
| `CRM_CONNECTOR.md` | The connector permission set `sfdc_a360_sfcrm_data_extract`, three ways to grant, additive deploys and lossy retrieve, revoking, SOQL audit, creating CRM streams through the Connect API |
| `ARCHITECTURE.md` | Coworker as entry point with hand-off to a custom sales agent; what search indexes cannot do and what they cost; options for sales questions |
| `DATA_MODEL_PATTERNS.md` | CRM → DMO mapping for sales agents: Event → Visit, territory, record types, currency conversion with DatedConversionRate, non-key joins, fact-table profiling, measuring Coworker adoption from the usage DMO |
| `SKILLS.md` | Coworker skills (AI Skills): create through `einstein/ai-skills` on API 68, publish, activate in Skill Builder, access, what doesn't work, how to write skills that drive the other agents |
| `templates/scripts/create_coworker_skill.py` | Creates (and optionally publishes) a Coworker skill from a Markdown file; dry run by default |
| `templates/permissionsets/` | Employee agent access (`agentAccesses` + `classAccesses`) and Data Q&A agent access |
| `templates/connector-delta/` | Deployable delta for the connector permission set: scoped grant, whole-object grant, revoke |
| `templates/apex/` | Anonymous Apex broad grant for sandboxes (objects, fields, Event/Task/User fields, check) |
| `templates/scripts/create_crm_streams.py` | Creates CRM data streams with Data 360's naming and categories; credentials from environment variables |
| `templates/demo-test-checklist.md` | Personas, record-access matrix, question sections, recomputed figures, reset list |

## Quick start

```bash
# 1. Is the user really set up for Coworker? (the group, not only the permission set)
sf data query -o <org> -q "SELECT Assignee.Name FROM PermissionSetAssignment WHERE PermissionSetGroup.DeveloperName = 'Access_Ai_Search'"

# 2. What can the CRM connector read today?
sf data query -o <org> -q "SELECT SobjectType, PermissionsRead, PermissionsViewAllRecords, PermissionsViewAllFields FROM ObjectPermissions WHERE Parent.Name = 'sfdc_a360_sfcrm_data_extract' ORDER BY SobjectType"

# 3. Open the objects you need (governed org: edit the delta, validate, deploy)
sf project deploy start --metadata-dir templates/connector-delta -o <org> --dry-run

# 4. Create the CRM streams (dry run first)
SF_INSTANCE_URL=... SF_CLIENT_ID=... SF_CLIENT_SECRET=... CRM_ORG_ID15=... CRM_CONNECTION_NAME=... \
  python3 templates/scripts/create_crm_streams.py
```

Then map per `DATA_MODEL_PATTERNS.md`, build the agent per `ARCHITECTURE.md`, and test with
`templates/demo-test-checklist.md`.

## Requirements

- `sf` CLI authenticated as an admin to the org; Python 3 (standard library only).
- For stream creation: an External Client App with the client credentials flow enabled, a run-as user
  with Data 360 admin access, and OAuth scopes that cover the REST API and Data 360 (the medtech org
  used an existing Data 360 ingestion app; check the scopes on yours). Credentials live in environment variables
  or a local `.env` that is never committed.
- Optional: the hosted Data 360 MCP server for building from Cursor (`../data360-hosted-mcp-toolkit/`).

## Conflicting guidance

Seven points where sources disagreed, with the recommendation and when the other side applies
(items 4 and 5 added after a check of field reports on 17 October 2026, items 6 and 7 on 9 November 2026):

1. **Connector grant method** (`CRM_CONNECTOR.md`): scoped Metadata delta for production and governed
   multi-org setups; `viewAllFields` per object when full-object exposure is accepted; Apex broad grant
   for sandboxes and proofs of concept.
2. **Product2 and Pricebook2** (`CRM_CONNECTOR.md`): blocked in one org, granted in another. Validate a
   one-object delta in your org before relying on either.
3. **Unmetered User-Based AI** (`ACCESS.md`): use the standard permission set
   `ManageUnmeteredSalesManagementUsers` if the org has one (licence added automatically); otherwise
   create a custom permission set with `PermissionsUnmeteredUserBasedAI` and assign licence plus
   permission set. Known bug bills some unmetered Coworker users anyway (2026-10-16).
4. **Is Unmetered part of Coworker access?** (`ACCESS.md`): earlier text said billing only; the support
   support and the Coworker product team say every `AISearchUser` user also needs the Unmetered PSL (
   2026-10-16). Assign it
   to every Coworker user.
5. **Does Coworker call the Data Q&A agent?** (`ARCHITECTURE.md`): a Tableau Next team member said no
   (2026-08-29); a field
   engineer later said yes, as a subagent next to the Tableau Next agent (2026-10-16). The newer
   statement says yes; verify in your org.
6. **Can Coworker skills be created by API?** (`SKILLS.md`, added 2026-11-09): an agent probed
   `einstein/ai-skills` on API 66, got `NOT_FOUND`, saw `AiSkill` as not createable and no Headless 360 recipe,
   and wrongly concluded "UI only". Superseded: `POST /services/data/v68.0/einstein/ai-skills` creates skills
   (proven in two orgs, 2026-11-08 and 2026-11-09). Still true: activation is Skill Builder only.
7. **Who can create Coworker skills?** (`SKILLS.md`, added 2026-11-09): earlier text said creating and
   editing needs AI Skill Manager, and a demo note said skills need AI Skill User / AI Skill Manager permission
   sets. Superseded: every Coworker user can create, edit and run their own skills through `AISearchUser`, and
   this cannot be blocked (engineering, 2026-11-02; support,
   2026-11-05). Still
   true: AI Skill Manager is needed to manage and distribute other users' skills. A product team remark that customers
   "can always create a new permission set" (2026-10-23) is untested and conflicts with support.

## Related toolkits

- `../data360-governance-toolkit/`: row-level security so Data 360 answers respect territory and role.
- `../data360-semantic-enrichments-toolkit/`: business rules that make the Data Q&A agent query correctly.
- `../data360-hosted-mcp-toolkit/`: connecting Cursor to the hosted Data 360 MCP server.
- `../agentforce-toolkit/lessons/`: Agent Script design lessons (Data Q&A fallback, cards, voice).
- `../data360-reference/`: standard DMO catalog.

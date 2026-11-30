# Data 360 governance toolkit

Row-level security in Data 360 (Data Governance → Policies) so that users see in Data 360, and in agents and
dashboards on top of it, what they see in core CRM and CRM Analytics: territory roll-up, role hierarchy, country by
role, full access for admins and integration users. Built headlessly through the Policy Builder's own controller,
because the public access-policies API is not enabled in most orgs.

## Contents

| File | What it is |
|---|---|
| `AGENT_INSTRUCTIONS.md` | Hard rules and order of work to give an AI agent |
| `GOTCHAS.md` | Every failure met so far (lockout, builder crash, 3-join cap, stale territory data, CRM Analytics misread) with the fix |
| `PATTERNS.md` | Proven policy designs: full access, Account territory+role, account-linked objects, fact table by customer territory, country by role |
| `scripts/dg_session.py` | Calls the DataGovernanceController (getPolicies, getPolicyById, createPolicy, deletePolicyById, hierarchies) for any `sf` org alias |
| `scripts/builder_capture.py` | Builds a rule in the real Policy Builder from a JSON spec and captures the createPolicy payload with the save blocked |
| `scripts/policies.py` | Full-access rule builder, `rollout` (full access first, then captured rules, admin-count watch with auto-removal), `delete`, `admin-count` |
| `scripts/helper_transforms.py` | SQL batch transforms + DMO mapping for the helper tables: territory/role ancestors, customer territory, non-CRM customers, country-role access |
| `scripts/crma_predicates.py` | Lists CRM Analytics dataset predicates grouped, with a guide to reading them |
| `templates/capture-specs/*.json` | Capture specs for each pattern (Account, child object, fact by territory, non-CRM by country, pilot) |
| `templates/rollout-checklist.md` | Before / per object / after checklist |
| `examples/medtech-sales/` | Worked example with results and the live builder payloads |

## Quick start

```bash
cd scripts
python3 dg_session.py -o <org> list
python3 helper_transforms.py -o <org> create territory_ancestor     # then run, schedule 05:00, map
python3 builder_capture.py -o <org> ../templates/capture-specs/account_territory_role.json /tmp/account.json
python3 policies.py -o <org> rollout --object-key <pkCfd>:ssot__Id__c:"Account Id" \
    --permission <FullAccessCustomPermission> --prefix Account_Access --label "Account Access" \
    --rule Territory_Role="Territory and Role"=/tmp/account.json --watch-dmo ssot__Account__dlm
```

## Requirements

- `sf` CLI authenticated to the org (an admin user with Data Governance access), Python 3, Playwright with Chromium
  (`pip install playwright && playwright install chromium`).
- Data 360 Hierarchy Ingestion done for Territory and Role (Setup → Hierarchy Ingestion) and the CRM streams for
  User, UserRole, Territory2, UserTerritory2Association, ObjectTerritory2Association (mapped to Sales Territory,
  User Sales Territory and a custom Account Territory DMO).
- MCP (optional): the org's Data 360 MCP server (`user-data360-<org>` namespace) for `d360_datastream_run`,
  `d360_datastream_update_sfdc` (full refresh interval) and `d360_transform_*`; everything else uses `sf api request rest`.

## Worked example

Medtech sales org sandbox, October 2026: Account, Opportunity, Case, Visit, Account Contact and Sales Data restricted;
numbers match core for four personas. See `examples/medtech-sales/`.

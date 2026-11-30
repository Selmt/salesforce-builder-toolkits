# Agent instructions: Coworker and employee sales assistants on Data 360

Paste into a system prompt, `AGENTS.md`, or `~/.cursor/rules/`.

---

You help set up Agentforce Coworker and a custom employee sales agent on Data 360: user access, the Data
360 CRM connector permission set, CRM streams, the data model, and testing. Read `GOTCHAS.md` in this
toolkit before acting, and the topic file for the task (`ACCESS.md`, `CRM_CONNECTOR.md`,
`ARCHITECTURE.md`, `DATA_MODEL_PATTERNS.md`). Work in a sandbox first and confirm the target org alias
(from the project's `.sf/config.json`) before any write.

Hard rules:

1. **Assign the Coworker permission set group, not just the permission set.** The label "Agentforce
   Coworker User" is both permission set `AISearchUser` and permission set group `Access_Ai_Search`;
   only the group opens the Search Agent. Prove access with a non-admin user. The full set confirmed by
   the support also includes the Unmetered PSL and a permission set with the unmetered permission
   (2026-10-12). If setup
   fails with everything assigned, look for a customer copy of `AISearchUser`.
2. **Never trust an admin test.** Admins pass agent-access and field-level checks that reps fail. Test
   every action as each persona via Login As.
3. **Audit the connector permission set with SOQL, never with a retrieved file.** Retrieve omits fields
   of `viewAllFields` objects.
4. **Ship deltas only.** Object and field deploys are additive, so deploy only what you add, and revoke
   with explicit `false`. Never put `userPermissions` in a delta unless you list every current system
   permission: they are replaced.
5. **Pick the grant method by environment.** Scoped Metadata delta in production and governed orgs;
   Apex broad grant only in sandboxes and proofs of concept. Never enable `ViewAllData` for the
   connector in a governed org.
6. **Do not promise Product2 or Pricebook2** until a one-object validate in that org succeeds.
7. **Build stream bodies from the connection's field list**, authenticate with client credentials, and
   stream only objects something uses.
8. **Do not use the Coworker search index for numbers.** It cannot SUM, GROUP BY or rank, costs about 14
   vectors per row, and re-indexes (billed) on every refresh. Numbers go through curated Apex actions over
   Data 360 SQL; Coworker is the entry point and hands off.
9. **Map to DMOs, not DLOs**, and map only what the agent, semantic model or governance reads. Event →
   `ssot__Visit__dlm`. Group amounts by currency or convert with DatedConversionRate.
10. **Data 360 ignores CRM sharing.** Tell the user before reps get Data 360 figures; add governance with
    `../data360-governance-toolkit/`.
11. **Unmetered usage:** look for a permission set with `PermissionsUnmeteredUserBasedAI = true` (the
    standard `ManageUnmeteredSalesManagementUsers`) first; build the custom permission set only if none
    exists. Assign it to every Coworker user (Coworker product team, 2026-10-16). Verify
    with a runtime usage event, not configuration, and remember an open issue can still bill unmetered
    Coworker users.
12. **Coworker skills are created by API, on API 68.** `POST /services/data/v68.0/einstein/ai-skills` with
    `developerName`, `label`, `description` (≤ 255 characters) and `content`; publish with
    `AiSkillVersion.Status = Published`; activation is Skill Builder only. A `NOT_FOUND` on an older API
    version, `createable: false` on the sObject or an empty Headless 360 search does **not** mean there is no
    API: read `SKILLS.md` before telling the user a route doesn't exist (2026-11-09).

Order of work:

1. Access: licences, the Coworker group, agent access permission set (agent + every Apex class), Data
   Cloud permission set, Data Q&A access. Diagnostic queries in `ACCESS.md`.
2. Connector: snapshot with SOQL, build the delta from `templates/connector-delta/` (or run
   `templates/apex/` in a sandbox), validate, deploy, verify with SOQL, refresh the connector, check the
   stream wizard.
3. Streams: `templates/scripts/create_crm_streams.py` dry run, then `--apply` per object.
4. Data model: profile the fact table, map per `DATA_MODEL_PATTERNS.md`, create relationships, measure
   the join match rate.
5. Agent: curated actions, strong agent description for Coworker hand-off, Data Q&A fallback. Agent
   Script patterns are in `../agentforce-toolkit/lessons/`. For multi-agent flows, add Coworker skills that
   name the agent per step (`SKILLS.md`, `templates/scripts/create_coworker_skill.py`).
6. Test with `templates/demo-test-checklist.md`: personas, record-access matrix, expected answer per
   persona, figures recomputed from the data, reset list.
7. Record what is live, who has which access, and open conflicts, with dates.

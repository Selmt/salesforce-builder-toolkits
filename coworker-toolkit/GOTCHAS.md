# Gotchas

Every failure met while building Coworker and a custom employee sales assistant on Data 360, with the
cause and the fix. Sources: a medtech sales org (October 2026), a pharma org (August and October 2026)
and a manufacturing org (May 2026), plus a check of field reports on 17 October 2026.

## Access

| Symptom | Cause | Fix |
|---|---|---|
| "You don't have access to Agentforce Coworker. The Agentforce Coworker permission set group isn't assigned to your user." although the user has the licence and a permission set called "Agentforce Coworker User" | Two components share that label: permission set `AISearchUser` and permission set group `Access_Ai_Search`. Only the group adds `SentOS_Agent_Access`, which opens the `SearchAgent` bot. | Assign the **group**. The licence `AISearchUserPsl` follows automatically. See `ACCESS.md`. |
| Coworker works for admins but not for the first real end user | Admin-level permissions (Customize Application, Manage Users) appear to bypass the agent access check (inferred). | Test with a non-admin persona before go-live. |
| The group assignment vanished | A (delegated) admin unassigned it. | Read the Setup Audit Trail; filter `Display` client-side. |
| An action fails only for reps | A field the action reads is not readable for the rep's profile (one case: `Opportunity.LastStageChangeInDays`), or an Apex class (utility or renderer) is missing from the access permission set. | Run every action as each persona; list every reachable class in the permission set. |
| Agentforce Builder: `ToolingConnectionException` | Builder needs an admin user. | Build as admin, test as personas via Login As in the panel. |
| `sf agent preview` of the published agent: "Invalid user ID provided on start session" | Known limitation (October 2026). | Use the panel in the org, or `sf agent preview --authoring-bundle <name> --use-live-actions`. |
| Reps see Data 360 figures for accounts they cannot open | Data 360 SQL does not apply CRM sharing. | Data governance policies: `../data360-governance-toolkit/`. |
| Usage is metered although the licence is assigned | The permission set on the licence lacks `PermissionsUnmeteredUserBasedAI`, or no permission set carries it. | Assign `ManageUnmeteredSalesManagementUsers` if it exists, otherwise build the custom permission set (`ACCESS.md` section 6). |
| Coworker setup: "One of the following permission set is missing: AISearchUser, SentOS_Agent_Access" | Part of the access set is missing: `AISearchUser` PSL, `Access_Ai_Search` group, Unmetered PSL, or a permission set with the unmetered permission (2026-10-12). | Assign all four (`ACCESS.md` section 1). |
| Coworker setup page shows ticks and "Progress: 60%" but nothing is created; after a reload it is back at Get Started (2026-11-06) | **Get Started** only expands the checklist. | Flip the toggle next to "Turn on Agentforce Coworker" and confirm **Turn On** (`ACCESS.md` section 7). |
| `Access_Ai_Search` group cannot be found or assigned before setup (2026-11-06) | In an org where Coworker was never on, the `AiSearch` group is installed by setup itself. | Assign the licences and permission sets, run setup, then assign the group (`ACCESS.md`, conflicting guidance "can the group be assigned before setup?"). |
| Coworker setup fails although everything is assigned | A customer copy of the `AISearchUser` permission set exists in the org (2026-10-15). | Rename the copy's API name. |
| Permission set groups contain `AISearchUser` that nobody added | The 10 October 2026 Winter '27 platform push auto-enabled it for all permission set groups (Salesforce support, 2026-10-13). | Review group contents after the push. |
| Unmetered Coworker users are billed anyway (`IsMetered = FALSE`, `IsBillable = TRUE`) | Known bug (2026-10-16). | Reference the bug; credit adjustments were granted. |
| Users with `UnmeteredUserBasedAnalytics` are still metered for Coworker | That permission doesn't cover Coworker (2026-10-16). | Every `AISearchUser` user also needs the Unmetered User-Based AI PSL (Coworker product team, 2026-10-16). |

## Connector permission set

| Symptom | Cause | Fix |
|---|---|---|
| Object missing from New Data Stream → Salesforce CRM | Object lacks `Read` or `View All Records` on `sfdc_a360_sfcrm_data_extract`. | Grant both (`CRM_CONNECTOR.md`). |
| Object visible, field missing | No field read and `viewAllFields` off. | Grant the field or `viewAllFields`. |
| SOQL on the permission set returns 0 rows | Old name `sfdc_c360a_sfdctrust_permSet` (renamed in Winter '25). | Use `sfdc_a360_sfcrm_data_extract`. |
| Retrieved file shows far fewer fields than expected | Retrieve omits `fieldPermissions` for objects with `viewAllFields = true`, and some objects. | Audit with SOQL on `ObjectPermissions` / `FieldPermissions`. |
| Revoked access still there after deploy | Object and field deploys are additive; omission removes nothing. | Deploy explicit `<readable>false</readable>`. |
| Deploy silently switched off `ViewAllData` or failed with "Permission ViewAllData depends on permission(s): ViewDataLeakageEvents, ViewEventLogFiles, ViewPlatformEvents" | `userPermissions` are replaced, and `ViewAllData` can be missing from the retrieved file. | Leave `userPermissions` out of a delta, or list every current one with its dependencies. |
| Deploy fails naming an object | The object exists in the reference org but not the target. | Build the delta from the target's own describe; drop the object. |
| Validate error "no CustomObject named OpportunityFieldHistory found" | History objects cannot be granted. | Drop them; history follows the parent. |
| Validate error on `Account.BillingPostalCode` (or other address, name, geolocation parts) | Compound sub-fields cannot be granted. | Grant the compound parent only. |
| `View All Field (Global)` rejected on deploy | It depends on View All Fields for objects outside the permission set. | Use per-object `viewAllFields`, or enable the global switch in Setup. |
| Validate sits `InProgress` for 25+ minutes after components passed | Long tail on this managed-namespace permission set. | Run with `--async` and poll; do not cancel and rerun repeatedly. |
| Product2, Pricebook2, Idea, PushTopic: "LicenselessIntegrationPermConstrainer does not allow type=permission, label= View All Product2" | The Cloud Integration User licence refuses `View All Records` on these objects; `Read` is allowed (retail production org, 2026-10-21). | Keep `Read` only. Product2 and Pricebook2 have no record sharing, so Read shows every record; confirm with the connection's field list (`CRM_CONNECTOR.md`, conflicting guidance 2). |
| Broad Apex grant reports "updated 4" but nothing changed | Older script versions called `Database.update(..., false)` without reading the results, so failures were silent. | Use the current `1_objects_read_viewall.apex`, which prints `@@ UPD` errors; verify with SOQL. |
| Pricebook2 "permission" error that comes and goes | Intermittent schema lookup 404, not a missing grant (2026-10-11). | Confirm the grant in `ObjectPermissions`, then retry. |
| CPQ objects (`SBQQ__Quote__c`): "user license Cloud Integration User doesn't allow the permission" | The connector's licence doesn't allow CPQ managed objects (2026-10-16). | Drop them from the delta. |
| Copado retrieve of the connector permission set reports success, no file written (`isRetrieved: false`) | Tool behaviour on this managed permission set (2026-10-07). | Retrieve with `sf` to a metadata dir, and audit with SOQL. |
| Metadata deploy (even `--dry-run` validation) of the connector delta fails: "You can't make changes to an integration permission set." | Seen in a production org on Winter '27 (264.8, Oct 2026); the same kind of metadata delta deployed in another org in Aug 2026. | Use the Apex DML route (`templates/apex/`, works in production too: update the `ObjectPermissions` row, insert `FieldPermissions`) or the Setup UI. Snapshot first, read back with SOQL. Measured in that production org: the full broad grant took about 3 minutes (565 objects, about 3,900 field rows), and Apex can also set `PermissionsViewAllFields = true` per object (557 objects), which the metadata route could not. Refused there: Product2, Pricebook2, PushTopic, Idea ("LicenselessIntegrationPermConstrainer does not allow"), plus setup and picklist objects. |
| Audit lists `CaseNumber`, `Status`, Event `StartDateTime`/`Subject`, RecordType or territory fields as missing | Fields without field-level security have no `FieldPermissions` row; the connector reads them anyway. | Compare against an org where the stream works, and only act on fields that are permissionable (`permissionable` in the sObject describe). |
| Event, Task, User: no object permission row can be inserted | Activity and user access come from system permissions. | Grant their fields only. |

## Streams and data model

| Symptom | Cause | Fix |
|---|---|---|
| Stream create refused: "sourceField X does not match the data type in source system" | Body built from the CRM describe. | Take fields and types from `POST /ssot/connections/{id}/objects/{obj}/fields`. |
| Stream create refused on `connectorDetails.type`, `columnMappingProperties` or `hasHeaders` | GET-only keys. | Leave them out. |
| Intermittent 401s from scripts | `sf` CLI access token went stale. | Client-credentials External Client App; new token per run. |
| A new CRM field never arrives in Data 360 | The stream was created before the field existed; adding a field is UI-only. | Data Streams → stream → Add Source Fields, then map it. |
| Deleted CRM rows (for example old territory assignments) still in Data 360 | Upsert without full refresh never deletes. | `fullRefreshIntervalDays: DAYS_10`, and a manual full refresh before go-live. |
| Visits mapped to Activity have no account | `ssot__Activity__dlm` has about 10 fields and no account. | Map Event to `ssot__CalendarEvent__dlm` with the standard pairs (owner, `RelatedAccountId`); Visit only on an older DMO without them (`DATA_MODEL_PATTERNS.md`, Conflicting guidance 1). |
| Participant type (`ParticipantObject`) and `WhatObject` / `WhoObject` empty everywhere | The data kit's ID-prefix formula ends in an empty else and returns null (2026-10-30) | Add a new formula with an explicit final value by additive stream PATCH and re-point the mapping pair (`CRM_CONNECTOR.md`) |
| Task cannot join Activity or EventRelation-style participants | Task DMO keyed on a custom task number instead of `Id` | Rebuild that DLO's Task map on `Id` (delete the map, POST it again; a key pair cannot be re-pointed by PATCH) |
| Opportunity has no `AccountId` in the DMO | Standard field is `ssot__CustomerAccountId__c`. | Map `AccountId` there. |
| Relationship already exists errors, or relationships seem missing | The relationships list pages; standard DMOs have more than 20. | `?creationType=Custom&limit=200`. |
| Data graph on Account has no sales | The sales → account relationship is on a non-key ERP id; real-time graphs do not follow non-key joins. | Add the Account id to the fact, or do not use graphs for sales. |
| A global sales total in the trillions | Local currencies added together. | Group by currency, or convert with DatedConversionRate (`DATA_MODEL_PATTERNS.md`). |
| Territory totals exceed the parent total | Accounts sit in several territories. | Count distinct accounts; never sum territories. |

## Coworker search index and agent behaviour

| Symptom | Cause | Fix |
|---|---|---|
| Coworker gives wrong or vague answers to "top 10 by sales" or "total by brand" | The search index retrieves text; it does not SUM, GROUP BY or rank. | Curated Apex actions over Data 360 SQL in a custom agent, or a semantic model with the Tableau Next agent (`ARCHITECTURE.md`). |
| A DLO cannot be added as a Coworker data source | Only DMOs are supported. | Map the DLO to a DMO. |
| Index build shows complete, but answers miss records | Later batches failed (out of memory); the index has chunks from successful batches only (engineer, 2026-08-27). | Compare distinct source records in the chunk table with DMO rows after the build. |
| DMO data source stuck "In Progress" | Can be a real stall, not only a long build (2026-10-08). | Run the progress check (runbook section 2C); if no fresh batches, open a case. |
| Coworker ignores a custom search index, retriever or parser | Not supported. | Use the custom index from a custom agent instead. |
| Index build on a multi-million-row table runs for hours; chunk count far above row count | About 14 chunks per row (one per text field value plus one JSON chunk; our measurement, confirmed by field reports). | Do not index code/amount tables. |
| Chunk and vector counts match, then chunks jump again | The build works in batches. | Real progress = distinct source records in the chunk table ÷ DMO rows. |
| Credits spike after every weekly reload | Every data change re-indexes, and every vector is billed. | Keep large refreshed facts out of the index. |
| Coworker does not hand off unless the user names the agent | Hand-off depends on agent descriptions. | Write a specific description with typical phrasings; test with unnamed everyday questions, or put the flow in a skill that names the agent per step (`SKILLS.md`). |
| Delegated employee agent refuses to show an interactive CLT card on Turn 2+ ("isn't able to render interactive cards") even though it has a CLT action (16 Dec 2026) | On Turn 2, the sub-agent returned to an LLM-reasoned `start_agent topic_selector` whose only tool is a transition without card capability mentioned, while Turn 1 history showed text-only tool results (`__supports_result_display__: false`). The router refused before transitioning, and Coworker paraphrased the refusal. | Promote the sole topic to `start_agent` (or use a deterministic `transition to @topic.<name>`), mention card rendering in `system.instructions` and `config.description`, activate the new version, and start a new Coworker chat (`../agentforce-toolkit/lessons/09-custom-lightning-types.md`). |
| Delegated CLT card renders in Coworker full-page LEX mainline, but not in standalone Coworker desktop/mobile apps or non-LEX endpoints (16 Dec 2026) | Coworker passes delegated CLT cards through as-is in LEX mainline when the sub-agent executes `__show_tool_results__`, but LWC-backed CLT renderers are limited to LEX mainline. | Verify in full-page LEX Coworker first; keep a separate text action (or HXL widget where supported) for non-LEX surfaces (`../agentforce-toolkit/lessons/09-custom-lightning-types.md`). |
| Adoption figures from the official usage-data queries look 3–4× too high, or miss action rows | `COUNT(*)` counts usage rows, not requests, and `GenAiGatewayFeatureName__c` is empty on action and turn rows; `UserId__c` can be `NOT_SET` (Data 360 SQL, 2026-10-30). | Count distinct `AiAgentInteractionId__c`, filter on `GenAiGatewayFeatureName__c` or `FeatureDescriptorName__c`, keep `005…` users (`DATA_MODEL_PATTERNS.md`). |
| Apex Data 360 query returns only part of the result | Only the first result page was read. | Follow every page (built in with `sfsqlquery`). |

## Coworker skills (AI Skills)

Details and the create script: `SKILLS.md`. Checked 2026-11-08 (medtech sandbox) and 2026-11-09 (retail
production).

| Symptom | Cause | Fix |
|---|---|---|
| "Skills can't be created by API" after probing `einstein/ai-skills` | The probe used API 66 or older: the resource answers `NOT_FOUND` there | Use `/services/data/v68.0/einstein/ai-skills`. Read `SKILLS.md` before claiming a route doesn't exist |
| `AiSkill` describe says `createable: false`, even with AI Skill Manager | Skills are created through the Connect resource, not as sObject records | `POST /services/data/v68.0/einstein/ai-skills` |
| Headless 360 MCP returns Omni-Channel "skills" for a Coworker skill request | No Headless 360 recipe for AI Skills; `Skill` / `SkillType` are routing skills | Use the Connect resource |
| Skill created and published but not in Coworker's `/` menu | Created skills are Inactive; activation has no API (`AiSkill.Status = Active` returns success and changes nothing) | Activate in Skill Builder: App Launcher → AI Skills → open → Activate |
| Description ends mid-sentence | The API cuts `description` at 255 characters without an error | Keep it under 255; the script refuses longer ones |
| New version has no content or description | `.../versions` stores neither reliably: with `frontMatter` plus `content`, and with front matter inside `content`, the version read shows no description, and version reads never return content (2026-11-09) | To change a skill, delete the `AiSkill` record and create the skill again; read the content back with `GET .../einstein/ai-skills/<developerName>` |
| Recreated skill gets the API name `<Name>_2` | A deleted skill's `developerName` stays reserved | Expected; the label is unchanged. Reference skills by label in composite skills |
| `sf api request rest ... -X DELETE` fails with "No 'mode' found in 'body' entry" | Bug in the beta `sf api request` command for DELETE without a body | Delete the record: `sf data delete record -s AiSkill -i <id>` (`AiSkill` is deletable) |
| A skill's "read only, never save" rule stops a demo of an end-to-end flow | The author assumed read only | Write rules per use case: allow creating and saving when asked; require a go only for publishing, activating and sending |
| Users see 0 skills in Skill Builder although `GET einstein/ai-skills` lists some | The listed ones are system (OOTB) skills, private to the Automated Process user | Expected; create your own |
| Users with only Coworker access, no skills permission set, can create skills; muting "Use AI Skills" in a permission set group doesn't stop them (manufacturing and other orgs, Nov 2026) | By design: "Use AI Skills" is bundled in `AISearchUser`, and there is no run-only permission in GA ("SkillExecutor" was left out: Skills product team, 2026-10-27) | Expected; no workaround (support, 2026-11-05). Give a few admins AI Skill Manager to review and clean up skills; customers who need run-only users log an IdeaExchange idea (`SKILLS.md`, Access) |
| An active skill has no effect on the Enterprise Knowledge / Agentforce Answers panel | Skills only run in the Coworker chat (`/` or intent); no global skills yet | Use the Coworker chat, or a custom agent for panel-like answers |

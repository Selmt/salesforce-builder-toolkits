# Key qualifier designations to make in `<TARGET>`

Generated `<YYYY-MM-DD HH:MM>` by comparing `<SOURCE>` against `<TARGET>`.

**Scope:** the transforms and mappings this run would create. Regenerate after each deployment pass; never work from
a stale copy.

**N designation(s) to make now**, grouped by data lake object so each object is opened once, and **M for fidelity
only** (no deployment step waits on them).

Every actionable row is a **data lake object** field. A qualifier is designated on the data lake side only; on a DMO
the qualifier value is inherited through the mapping from whichever DLO fed each row, so there is nothing to set there.

There is no API for any of this. Every row is a Data Cloud Setup action.

## How to do one

1. Data Cloud Setup in `<TARGET>`; open the data lake object named in the heading.
2. Find the **base field**, not the `KQ_` column (it does not exist yet and cannot be created directly).
3. Designate it as key-qualified. The platform then materialises `KQ_<field>__c`.
4. **Second act:** make the named assignment (Setup → Key Qualifiers) for the source system this field belongs to.
   Without it the column exists and serves null.
5. Assign by source system, not by object: two fields on one object can belong to different qualifiers.
6. Tick the box.

## Needed now

### `Web_Engagement_Events_1A2B3C4D__dll`

| | Base field | Key qualifier column | Feeds | Qualifier (source system) |
|---|---|---|---|---|
| [ ] | `Account_Id__c` | `KQ_Account_Id__c` | `ssot__Account__dlm.KQ_Id__c` | `<WEB>` |

### `CRM_Account_Home__dll`

| | Base field | Key qualifier column | Feeds | Qualifier (source system) |
|---|---|---|---|---|
| [ ] | `External_Account_Id__c` | `KQ_External_Account_Id__c` | `ssot__Account__dlm.KQ_External_Id__c` | `<WAREHOUSE>` |
| [ ] | `Id` | `KQ_Id__c` | `ssot__Account__dlm.KQ_Id__c` | `<CRM>` |

## Will NOT arrive from a designation

- `CRM_Contact_Home__dll -> ssot__AccountContact__dlm: KQ_OwnerId__c`. The DMO has no `KQ_OwnerId__c` column to map
  into. That column exists only while a live Custom or Standard relationship joins on the DMO base field. Fix the
  relationship, not the mapping; the pair back-fills by itself once the column exists.

## For fidelity only

| | Data lake object | Base field | Key qualifier column | Notes |
|---|---|---|---|---|
| [ ] | `CRM_Contact_Home__dll` | `OwnerId__c` | `KQ_OwnerId__c` | No deployment step reads it; the API drops a `KQ_` target from a `fieldMapping` without error |

## When you are done

Re-run the gate/worklist. It exits 0 once no actionable designation is outstanding; then continue the deployment.

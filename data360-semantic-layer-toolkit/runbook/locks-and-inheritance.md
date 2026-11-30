# Locks, inheritance and app-managed models

Many orgs already contain semantic models created by Salesforce apps and data kits (for example
`sfm_Agentforce_Analytics_Foundations` and the models of the Service Agent Analytics app), plus models that users
extended from them. This file explains what can be edited, how changes flow downstream, and how to repair
dashboards when an app-managed model changes under them. Findings from July and August 2026.

## 1. Read the lock state first

Every model GET (and `d360_sdm_list`) carries:

| Field | Meaning |
|---|---|
| `sourceCreation` | `Application` (created by an app or data kit), `Workspace` (created by a user in Tableau Next), `DataCloud` (created through Data 360 / REST) |
| `sourceCreationName` | the app that owns an `Application` model |
| `isLocked` | true when some actions are blocked |
| `lockedActions` | which actions and why, e.g. `EDIT: [EDIT_LOCKED]`, `EDIT: [DATA_KIT_LOCKED], DELETE: [DATA_KIT_LOCKED]` |
| `baseModels` | the model(s) this one extends |

- `isLocked` and `lockedActions` are computed from the capabilities set on the SDM. There is no Connect API to lock
  or unlock a semantic model (a Data 360 engineer, Oct 2026).
- An app template's `SemanticModelUpsert` sets only `EDIT_LOCKED`, unless the template also sets `deleteLocked`
  (Oct 2026).
  An app model without `deleteLocked` can therefore still be deleted; do not read the absence of a `DELETE` lock as
  permission to delete it.
- `DATA_KIT_LOCKED`: managed data-kit content. Treat it as read-only source by default. The lock can be cleared
  with the **Manage Capability Lock** action (May 2026), but only do that on a model you own or have
  agreement to change, because the data kit's next update can conflict with local edits.
- `EDIT_LOCKED` on an `Application` model: an app-ownership lock. Writes to its definitions are rejected, and
  even a successful edit can be overwritten by the next app refresh. Do not try a write "to see"; on a production
  model in use that risks a partial change.
- `SemanticModelLock` (an entity of the authoring API) is a different thing: a short-lived, user-owned "someone
  is editing" lock that expires on its own. Removing it does not clear `EDIT_LOCKED`.

## 2. Inheritance

A model can extend a base model (`baseModels`). The extension sees everything the base has (objects, logical
views, calculated fields, metrics, parameters) and adds its own. Chains of three or four levels are common:

```
data-kit foundation model          DATA_KIT_LOCKED   (objects and logical views only)
  └── app model                    EDIT_LOCKED       (app's calculated fields and metrics)
        └── user extension A       unlocked
              └── user extension B unlocked
```

- **Calculated fields propagate downstream.** A field created on a model appears in every descendant. Convenient,
  but a wrong formula also propagates to every descendant, including models owned by other users.
- **Deletions propagate too.** In July 2026 an update of an app-managed model removed 14 calculated fields. Every
  descendant lost them, and two production dashboards whose visualizations used them broke ("field not found").
  Metrics on the model were intact; only calculated fields went.
- Fields created on a descendant do not flow up.

## 3. Repairing dashboards after an app-managed model changed

1. **Inventory.** For each model in the chain, list calculated dimensions, calculated measures, metrics and
   parameters (separate sub-collection GETs; see `models-and-relationships.md` section 8). Diff against a backup
   or against the visualizations' field references to get the missing set.
2. **Map visualizations to models.** For each broken dashboard, list each visualization's `dataSource` and the
   missing fields it references. Some will be bound to the locked model, some to unlocked descendants.
3. **Recover formulas** from backups, from an older export, or from a sibling model that still has them. Formulas
   from another model may reference objects by different names (a base object versus a logical view member);
   adapt references and validate before creating.
4. **Recreate in the highest unlocked model** that every affected visualization can see. One create there
   propagates to all its descendants. Respect dependency order (a field that references another field comes
   second).
5. **Re-point the visualizations that were bound to the locked model** to that unlocked descendant (which is a
   superset of the locked model). Use the Tableau Next REST API; a Metadata API re-point of a visualization to a
   `DataCloud`-sourced model fails at finalize.
6. **Validate** every touched model (`POST .../validate`), confirm the descendants show the new fields, query each
   field, and open each dashboard.

The durable alternative is a model you own (`sourceCreation: DataCloud`) built on the same foundation objects,
with dashboards re-pointed to it. It removes the app-refresh risk at the cost of a rebuild; pick it when the
dashboards must not break again.

## 4. Updating a model without wiping it

- `PATCH /ssot/semantic/models/{model}` with only model-level fields (`label`, `description`, `agentEnabled`,
  `businessPreferences`, `categories`, `queryUnrelatedDataObjects`, `currency`, `isAiDrafted`, `app`,
  `sourceCreation`) merges onto the model and leaves children alone.
- The self-hosted MCP tool `d360_sdm_update` behaved as a **full replace**: called with only `businessPreferences`
  (August 2026), it removed every data object, relationship, calculated dimension and calculated measure of the
  model. Everything had to be recreated from a snapshot. Do not call it without the complete child payload; use
  REST PATCH for model-level fields and child-level endpoints for the rest.
- Before any model-level write, save a full export (model GET plus the calculated and metric sub-collections).

## 5. Deleting things safely

- Deleting a relationship can leave measures spanning two disconnected fact trees; `validate` reports them only
  afterwards. Run `validate` after every delete, and list measures that reference both sides before deleting.
- Deleting a calculated field used by visualizations breaks them with no warning. Search visualization bodies for
  the field name first.
- Rollback for a created field is a delete; rollback for a deleted field is a re-create from the backup (there is
  no undelete).

## Conflicting guidance

| Topic | Recommended | Other guidance | When the other side applies |
|---|---|---|---|
| Model-level update | REST `PATCH` with only model-level fields (partial body merged; vendor-verified June 2026). | The MCP `d360_sdm_update` tool replaced the whole model including children (August 2026). | Use the MCP tool only with the full model payload, after a backup. |
| Where to fix missing fields | Recreate in the highest unlocked descendant and re-point visualizations bound to the locked model. | Ask the app owner to unlock the app model and fix it there. | Only when the original bindings must be preserved and the owner can guarantee the next app refresh will not revert the change. |
| `DATA_KIT_LOCKED` | Read-only by default; the lock can be cleared with the Manage Capability Lock action (May 2026). There is no Connect API to lock or unlock a model; lock state is computed from capabilities (Oct 2026). | Superseded: "`DATA_KIT_LOCKED`: managed data-kit content. Not editable or deletable by customers." | Keep treating it as read-only unless you own the change and accept that a data-kit update may conflict with it. |

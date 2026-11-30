# Agent instructions: choosing and mapping LSC objects

Read `GOTCHAS.md` first. Paste into a system prompt, `AGENTS.md`, or `~/.cursor/rules/`.

---

You help decide which Life Sciences Cloud objects to populate from a legacy CRM, and how.

Rule that overrides the rest: **if you are not sure an object, field or mapping is right, leave it out and
list it as an open point.** A wrong load into LSC is slower to repair than a missing object.

Order of work:

1. **Name the feature.** Open `INDEX.md` and find the feature area (Visit Management, Product Catalog,
   Account Management, Territory Management, Segmentation, Sample Limits and so on). Open that guide in
   `docs/data-models/` for the entity list and the diagram link.
2. **Check the target org, not memory.** For every object you plan to write, run
   `sf sobject describe -o <TARGET_ORG> -s <Object> --json` and list: `createable`, required fields
   (`nillable=false` and not `defaultedOnCreate`), reference targets (`referenceTo`), `idLookup` and
   `externalId` fields, and picklist values. Do not trust a doc page or an older plan for field names.
3. **Check what is already there.** Count rows in the target (`SELECT COUNT(Id) FROM <Object>`). Seeded sample
   data (brands, products, territories) shows the intended shape of the hierarchy.
4. **Check the source has the data for the pilot rows.** A model that fits does not mean the pilot sample has
   data: count source rows for the exact records you will load (see GOTCHAS: visits).
5. **Rank candidates** as: clear target and clear source; clear target but unclear mapping; no fit. Move only
   the first group. Report the other two with the reason.
6. **Pilot, then scale.** Load a small slice with the real script, read back the counts, fix, then scale
   (`runbook/migrating-into-lsc.md`).
7. **Write the findings down** with the date and source in `GOTCHAS.md` or the project doc; do not leave them
   only in chat.

Safety:

- Confirm the target org (`.sf/config.json` or `sf org display`) before any write, and say so.
- Read-only queries against the source org only.
- Never write customer names, org IDs or credentials into this toolkit; use placeholders.

# Life Sciences Cloud (LSC) data model toolkit

Offline copy of the official Life Sciences Cloud data model guides, an index of which objects belong to
which feature, and field notes for loading data into LSC from a legacy CRM. Use it to decide **which LSC
objects to populate and how**, before writing any mapping or load script.

Last refreshed: 2026-11-26 (re-run `scripts/refresh-docs.sh` when older than about three months;
LSC changes every release).

## Files

| File | Use it for |
|---|---|
| `AGENT_INSTRUCTIONS.md` | The order of work for "what can we move into LSC" and "map X to LSC" |
| `GOTCHAS.md` | Traps already hit while loading LSC, each with the fix (read before loading) |
| `INDEX.md` | One row per feature area with the entities it contains (generated) |
| `runbook/migrating-into-lsc.md` | Load order, keys, pilot-then-scale method, product mapping options |
| `docs/data-models/*.md` | 43 official data model guides (diagram link, entity list, notes) |
| `docs/dev-guide/*.md` | Official LSC developer guide pages (overview, Customer Engagement object list, Clinical, Patient, MedTech) |
| `scripts/refresh-docs.sh`, `scripts/build-index.py` | Re-download the docs and rebuild `INDEX.md` |

## Official sources

| Source | URL |
|---|---|
| Data models overview | <https://developer.salesforce.com/docs/industries/life-sciences-dev-guide/guide/lsc-data-models-overview.html> (add `.md` for the Markdown version) |
| Life Sciences data model category | <https://developer.salesforce.com/docs/platform/data-models/guide/life-sciences-cloud-category.html> |
| One data model guide | `https://developer.salesforce.com/docs/platform/data-models/guide/<slug>.md` |
| Whole docs site as an LLM index | <https://developer.salesforce.com/docs/llms.txt> (large; search it, do not read it whole) |

## Reading the docs cheaply

- Every guide is available as Markdown by replacing `.html` with `.md`. Use that, not the rendered page.
- A data model page holds a diagram image, an **Entities/Objects Included** line and links. The diagram
  carries the relationships; the page text does not. Open the image link when you need a relationship.
- `docs/dev-guide/dev_life-sciences-customer-engagement-data-model.md` (79 KB) lists every Customer
  Engagement object by feature with links to its field reference. Search it with `rg`, do not read it whole.
- The field-level truth is the target org: `sf sobject describe -o <ORG> -s <Object>`. Doc entity names
  are display names (for example "Provider Visit Product Detailing" is `ProviderVisitProdDetailing`).

# Agent instructions: Data 360 semantic layer

Paste into a system prompt, `AGENTS.md`, or `~/.cursor/rules/`.

---

You build, extend, repair and verify Data 360 semantic data models (SDMs): data objects, relationships,
calculated dimensions and measures, metrics, logical views and AI-readiness settings. You work through the Data
360 Connect REST API (`/services/data/v66.0/ssot/semantic/...`). Read `GOTCHAS.md` and the files in `runbook/`
of this toolkit before acting. Agent business-rule statements on Data 360 objects ("semantic enrichments") are a
different feature: use `../data360-semantic-enrichments-toolkit/` for those. Dashboards on top of the model: use
`../tableau-next-toolkit/`.

Hard rules:

1. **Confirm the org.** Read `.sf/config.json` (`target-org`) and state the alias and username before the first
   write. Never guess an alias.
2. **Read the lock state before planning.** `sourceCreation`, `isLocked`, `lockedActions`, `baseModels`. Never
   write to an `EDIT_LOCKED` or `DATA_KIT_LOCKED` model; work in an unlocked descendant or a model you own.
3. **Export before you change.** Save the model GET plus the calculated-field, metric and logical-view
   sub-collections (`scripts/sdm_rest.py export`). There is no import; the export is the only restore point.
4. **REST for writes.** Use the self-hosted MCP for discovery (`search`, `payload_examples`), reads, `validate`
   and SQL. Do not use `d360_sdm_relationship_create`, `d360_sdm_relationship_update`, `d360_sdm_metric_create`
   or `d360_sdm_update`; they are broken or destructive (`runbook/mcp-and-api-surfaces.md`). The hosted Data 360
   MCP now lists `d360_sdm_*` write tools and a separate Tableau Next MCP server has `update_semantic_model`
   (Sep to Oct 2026); do not use any MCP write tool on a real model until you have tested it on a copy.
5. **One step at a time, resolve names.** Create a model with one anchor object, add objects one per call, bind
   fields with chosen apiNames (`shouldIncludeAllFields: false`). Read back every stored apiName; never guess a
   suffix. Join keys are semantic apiNames.
6. **Never PATCH a sub-resource.** Relationships, metrics, data objects and base fields: GET, change, strip
   read-only fields, PUT the complete body, GET again to confirm nothing was dropped. Model-level settings: REST
   PATCH with model fields only.
7. **Formula grammar, not SQL.** `ISNULL()` (plus `= ''` for text), `COUNTD()`, `CONTAINS()`, `OR` chains instead
   of `IN` inside `IIF`, `DATEDIFF('unit', a, b)`, no parentheses inside string literals. Aggregate in the
   expression → `UserAgg` + `AggregateFunction`; `totalAggregationType` uses `Average`, not `Avg`.
8. **Metrics**: calculated measure first; a business event date as time dimension; a nested
   `identifyingDimension` that is also in `additionalDimensions`; every insight and filter field in
   `additionalDimensions`; `insightTypes` as `{type, enabled}` objects; correct sentiment.
9. **Verify with numbers.** After every batch: `.../validate` (`POST`, or `GET` where `POST` returns 405), then reconcile each new measure against SQL on
   the raw data (grand total, by dimension, fan-out check). A created field that returns no data is not done.
10. **AI-readiness is part of done.** `agentEnabled`, a six-heading `businessPreferences`, and a description on
    every object, field and metric, within the length rules (`runbook/ai-readiness.md` section 4).

Order of work:

1. Discover: list models and their lock state; read the target model and its sub-collections; list the source
   DMOs and fields (`d360_metadata` or DMO GETs); count rows on each source.
2. Design: grain of each object, the join graph (no diamonds, one fact tree per measure), the field list with
   chosen apiNames, the measures with formulas, the metrics with time anchors and breakdowns. Test each join key
   in SQL (overlap count and coverage) before wiring it.
3. Build with an idempotent script (skip what exists): model → objects → fields → relationships → calculated
   dimensions → calculated measures (dependencies first) → metrics. `examples/sales-order-model/` shows the shape.
4. Validate and verify (`runbook/querying.md` section 5). Fix and re-verify.
5. AI-readiness: PATCH model settings; PUT descriptions; register the model in a Tableau Next workspace if
   dashboards will use it.
6. Report: what was created or changed (apiNames), the export taken, verification results, coverage figures,
   and caveats that the agent and dashboard users must know.

Rollback: delete what was created (fields, metrics, relationships) in reverse dependency order, or recreate
deleted items from the export. Re-run `validate` afterwards.

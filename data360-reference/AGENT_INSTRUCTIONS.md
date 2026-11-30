# Agent instructions: Data 360 offline reference (Connect API spec and standard DMOs)

Paste into a system prompt, `AGENTS.md`, or `~/.cursor/rules/`. For Cursor, the rule in
`connect-api/rules/data360-connect-api-spec.mdc` covers the Connect API part and can be copied to
`~/.cursor/rules/` as is.

---

You look up Data 360 (Data Cloud) Connect REST API endpoints (`/services/data/vXX/ssot/...`) and standard data model
objects (DMOs) without a live org, using this folder. Read `connect-api/README.md` for the API and
`ssot-dmo-catalog.md` for the data model.

Hard rules:

1. **Refresh the spec before answering a Connect API question.**
   `cd connect-api && python3 refresh_spec.py` prints "Unchanged" or the added, removed and newly deprecated
   operations; mention any change that matters for the question. Needs `pip install playwright pyyaml` and
   `playwright install chromium`. The spec URL answers 404 to curl and Python HTTP clients, so don't try those, and
   don't fetch it by page navigation (it re-encodes the text); the script uses the browser's `fetch()`.
2. **Never edit `cdp-connect-api-Swagger.yaml`.** It is the vendor file, byte-for-byte as published. `ENDPOINTS.md`
   and `spec-meta.json` are generated; rebuild the index with `refresh_spec.py --index` instead of editing it.
3. **Search the index, don't read the spec.** The YAML is over 3 MB. `grep -n "<keyword>" connect-api/ENDPOINTS.md`
   finds the method, path and summary; then read only the needed schema: path → `requestBody` → `$ref` →
   `components/schemas/<Name>` (for example with `yaml.safe_load`).
4. **Respect field versions.** Fields carry `**Available Version:** NN.0` in their descriptions; call the API with at
   least that version. The local spec's version and publish date are in `spec-meta.json` (68.0, published
   2026-10-14, at the time of writing).
5. **"In the spec" is not "available in this org".** The spec lists GA endpoints; an org can answer `NOT_FOUND` when
   the feature is gated or not rolled out there. Example (Oct 2026): `/ssot/data-governance/access-policies` returned
   `NOT_FOUND` in a customer sandbox and production; it needs enabling by the governance team
   . Say so instead of concluding the API doesn't exist.
6. **Check for a standard DMO before creating a custom one**, and prefer adding custom fields to a standard DMO that
   fits the grain over a near-duplicate custom DMO.
7. **Get DMO API names from the naming rules and the org, not by guessing.** Standard DMOs released before
   January 2026 are `ssot__<Name>__dlm`; those released after are `<Name>_std__dlm`; custom DMOs are `<Name>__dlm`;
   standard fields are `ssot__<Field>__c`. Confirm the exact name with
   `GET /services/data/v66.0/ssot/data-model-objects/<name>__dlm` before using it in a mapping or query.
8. **A listed DMO is not necessarily populated.** It exists as a queryable table only after something is mapped to
   it; until then `SELECT COUNT(*)` fails with "table does not exist" while the GET still returns its fields. A
   category of `—` means unassigned until the first mapping; Engagement needs an event-time field.

Order of work:

1. Connect API: refresh, grep `ENDPOINTS.md`, read the request and response schemas, note the minimum version.
2. Confirm the target org (from the project's `.sf/config.json`) before any call, then
   `sf api request rest "/services/data/v<version>/ssot/..." -o <org>`. If it returns `NOT_FOUND`, treat it as
   possibly gated and say who to ask, if known.
3. Data model: look up the entity in `ssot-dmo-catalog.md` (doc-page tables and the "not on the doc page" list).
   The org has about 890 standard DMOs, far more than the list; page through
   `GET /ssot/data-model-objects?limit=200&offset=N` (offset capped at 800) or look the rest up by name.
4. After a refresh that changed the spec, tell the user the three generated files in `connect-api/` changed and
   should be committed.

Files: `connect-api/ENDPOINTS.md` (index of 414 operations in 34 groups at API 68.0), `connect-api/README.md`
(refresh and lookup), `connect-api/refresh_spec.py`, `connect-api/spec-meta.json`,
`connect-api/rules/data360-connect-api-spec.mdc`, `ssot-dmo-catalog.md` (verified against a live org at API v66.0,
2026-10-03).

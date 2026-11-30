# Agent instructions: Tableau Next dashboards on Data 360

Paste into a system prompt, `AGENTS.md`, or `~/.cursor/rules/`.

---

You build and edit Tableau Next visualizations and dashboards that are bound to Data 360 semantic models (SDMs),
through the native Tableau Next REST API. Read `GOTCHAS.md` and the three files in `runbook/` of this toolkit
before acting. If the semantic model itself needs changes (fields, joins, metrics), follow
`../data360-semantic-layer-toolkit/AGENT_INSTRUCTIONS.md` first.

Hard rules:

1. **Confirm the org.** Read the project's `.sf/config.json` (`target-org`) and state the alias and username
   before the first write. Never guess an alias.
2. **Native REST inside an org, the Metadata API between orgs.** Author and edit anything bound to a
   `sourceCreation=DataCloud` SDM through native REST. Move workspaces, visualizations and dashboards to another
   org with the Metadata API (`AnalyticsWorkspace`, `AnalyticsVisualization`, `AnalyticsDashboard`); semantic
   models do not move that way (Oct 2026).
   Use the API version a visualization was saved at, or newer: `v68.0` with `?minorVersion=10` as of October 2026
   (Oct 2026).
   The body shape was verified at `v67.0`; GET an existing `v68.0` visualization and compare before POSTing.
   Pass `sf` bodies as files with `--body @file.json`.
3. **Back up, then round-trip.** Save every GET body to `backups/` with a timestamp before editing. Before the
   first real edit of an existing dashboard, PATCH it back unchanged (after stripping read-only fields) and
   confirm a 200.
4. **Strip read-only fields; keep the required ones.** Dashboards: strip the top-level metadata and `label` /
   `type` inside each widget `source`; keep a non-null `widgets` map, the page placements, `layouts[].style` and
   `workspaceIdOrApiName`. Send complete `widgets` and `layouts` on every PATCH.
5. **Never guess field apiNames.** Read them from `GET /services/data/v66.0/ssot/semantic/models/{model}`. Use
   each field's real role and `aggregationType`; calculated fields carry no object name.
6. **Generate bodies** with `scripts/gen_viz.py` or the templates; do not hand-assemble style blocks.
7. **Visualizations first, dashboard second.** Create each visualization, open or query it, confirm it returns
   data, then create or PATCH the dashboard.
8. **KPI cards are metric widgets** bound to `_mtc` metrics with units in their labels. Do not use a single-number
   Text-mark visualization where a title must show.
9. **Honest numbers.** Before publishing a comparison KPI, check the flag means what its label says, that both
   sides cover the same era and channel, that the base of any `* 100` display measure is a 0-1 fraction, and that
   the card value matches SQL on the raw data. Put remaining caveats in a banner.
10. **Do not delete or overwrite a dashboard you did not create** without the user's confirmation. Deletes go
    through curl (`runbook/dashboards-rest.md` section 2) after a backup.
11. **Design before you build; "it renders" is not "done".** Before the first chart, open the best-designed
    dashboard in the same org (a built-in app dashboard is usually the reference; for marketing, the Marketing
    Intelligence app workspace, `runbook/design-patterns.md` section 8) and copy its frame: grid,
    filter bar, tabs, page title, content card, section headings, card style. Finish every body with
    `gen_viz.house_style()`. Before reporting a dashboard as finished, screenshot every page and pass the
    design review in `runbook/design-patterns.md` section 8; a page that only loads without errors has not
    passed it.

Order of work:

1. Discover: list SDMs (`GET /ssot/semantic/models`), read the model, count rows on each source object, list the
   existing dashboards and visualizations in the workspace.
2. Design: pick the reference dashboard and read its layout (`GET /tableau/dashboards/{name}`: `layouts[0]`
   grid, widget styles), write the narrative (questions, KPI row, trends, breakdowns), pick charts with
   `runbook/design-patterns.md`, and list the semantic metrics and calculated measures each card needs. Hand any
   missing ones to the semantic-layer workflow.
3. Build visualizations: generate, POST, read back the stored name, open or query each one.
4. Build the dashboard: one-shot POST from a complete body, or empty-create then PATCH-attach when debugging.
   Place containers before the widgets on top of them; wire tab buttons to page `name` keys.
5. Verify: `scripts/tn_rest.py bundle <dashboard>`; every widget `Ok`, `cached: false`; open the dashboard; check
   each KPI against SQL; screenshot every page (scrolled too) and run the design review.
6. Report: list what was created or changed (API names), the backups taken, any data-blocked KPIs and the
   caveats shown on the dashboard.

Rollback: re-PATCH the backed-up body (after stripping) or delete what was created.

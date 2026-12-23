# Tableau Next toolkit

Building and editing Tableau Next visualizations and dashboards on Data 360 semantic models, headlessly, through
the native Tableau Next REST API: which API and version to use, the GET-strip-PATCH edit loop, the required
visualization style fields, KPI cards as native metric widgets, blank-dashboard debugging, and the design
patterns that kept executive KPIs honest. Learned on live builds between June and December 2026.

The semantic model underneath (fields, joins, calculated measures, metrics, AI-readiness) is covered by
`../data360-semantic-layer-toolkit/`. Agent business rules ("semantic enrichments") are a different feature,
covered by `../data360-semantic-enrichments-toolkit/`.

## Contents

| Path | What it is |
|---|---|
| `AGENT_INSTRUCTIONS.md` | Hard rules and order of work to give an AI agent |
| `GOTCHAS.md` | Every error met so far (parser errors, null widgets, style validation, blank dashboards, Metadata API finalize failure) with cause and fix |
| `runbook/dashboards-rest.md` | REST vs Metadata API, versions, calling patterns, GET-strip-PATCH, empty-create then attach, widget types, DELETE via curl, blank-dashboard diagnosis |
| `runbook/visualizations.md` | Body skeleton, field rules, required style keys, chart recipes (bar, multi-series line, heatmap), percentages, KPI cards as metric widgets |
| `runbook/design-patterns.md` | Narrative, chart choice, KPI triples, honest KPIs (confounds, era scoping, vanity denominators, outliers), filters across models, publish checklist |
| `runbook/email-dashboards.md` | Email campaign dashboards: tab structure, rate definitions, open rate and bot traps, funnel, survey answers (Dec 2026) |
| `runbook/data-apps.md` | Tableau Next Data Apps (Dec 2026): server-side React/TS drafts via MCP, six query kinds, workspace publish to `/tableau/dataApp/<name>`, permissions, viewer `API Enabled` and CSP gotchas |
| `scripts/screenshot_dashboard.py` | Headless screenshots of dashboard pages, with scroll steps, for the design review (`runbook/design-patterns.md` section 8) |
| `scripts/tn_inventory.py` | Export a workspace's or dashboard's bodies and print a one-line-per-widget layout summary; `--scan-filters` lists the filter, sort and fit shapes used across an org's charts |
| `scripts/gen_viz.py` | Generator for v67 minor 10 visualization bodies (bar, line, heatmap, stacked horizontal bar, single number), finishing helpers (`house_style`, `exclude`, `at_least`; see `runbook/design-patterns.md` section 8) and dashboard widgets (text, container, filter, metric, button, viz) |
| `scripts/tn_rest.py` | GET / strip / PATCH / POST / DELETE / bundle helper using the sf CLI session; backs up before every write; API path version from `--version` or `TN_API_VERSION` (default `v68.0`) |
| `templates/` | Placeholder bodies: three visualizations, empty-create and full two-page dashboard, workspace asset registration, read-only field lists |
| `examples/service-kpi-dashboard/` | Worked example: two-tab service dashboard with a KPI triple, split trend, caveat banner, stacked bar and heatmap |

## Quick start

```bash
ORG=<alias from .sf/config.json>
cd scripts

# read the model to get exact field apiNames, roles and aggregation types
sf api request rest "/services/data/v66.0/ssot/semantic/models/My_SDM" -o "$ORG" > /tmp/model.json

# generate and create a visualization
python3 gen_viz.py bar --model My_SDM --workspace My_Workspace \
  --label "Net Sales by Region" --name Net_Sales_by_Region --dim Region --measure Net_Sales_clc -o /tmp/viz.json
python3 tn_rest.py -o "$ORG" post visualizations /tmp/viz.json

# edit an existing dashboard safely
python3 tn_rest.py -o "$ORG" get dashboards My_Dashboard > /tmp/dash.json
python3 tn_rest.py -o "$ORG" strip dashboards /tmp/dash.json > /tmp/patch.json
python3 tn_rest.py -o "$ORG" patch dashboards My_Dashboard /tmp/patch.json   # round-trip first, then edit
python3 tn_rest.py -o "$ORG" bundle My_Dashboard
```

`tn_rest.py` calls `v68.0` by default (Oct 2026): use the API version a visualization was saved at, or newer,
because older versions return `422 DOWNGRADE_VERSION_ERROR`.
The generated body shape was verified at `v67.0` with `minorVersion=10`; GET an existing `v68.0` visualization and
compare it before POSTing on `v68.0`. To move content to another org, use the Metadata API path in
`runbook/dashboards-rest.md` section 1.

## Requirements

- `sf` CLI authenticated to the org; Python 3 (standard library only); `jq` for the curl recipes.
- Tableau Next enabled with creator access, a workspace, and read access to the semantic model in Data 360.
- No MCP server is needed. The Data 360 MCP servers have no Tableau Next dashboard or visualization tools; for
  semantic-model reads and queries see `../data360-semantic-layer-toolkit/runbook/mcp-and-api-surfaces.md`. A
  separate Tableau Next MCP server exists and has an `update_semantic_model` tool (Sep 2026);
  this toolkit does not depend on it. As of October 2026 that server also authors visualizations
  (`create_visualization`, server-styled from a slim spec) and dashboards (`create_dashboard` + `edit_dashboard`
  operations) end to end; its pitfalls are in `GOTCHAS.md`, section "Tableau Next MCP server" (live build,
  Oct 2026).

## Credits

Visualization style mechanics, the chart catalog and scripted layout patterns build on the Tableau skills (`tableau-next-author`). This toolkit adds what live builds
showed on top of it; differences are listed in the "Conflicting guidance" section of each runbook.

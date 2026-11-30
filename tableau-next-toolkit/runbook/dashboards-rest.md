# Dashboards and visualizations over REST

How to create and edit Tableau Next dashboards and visualizations that are bound to a Data 360 semantic model
(SDM), headlessly. Findings are from live builds between June and October 2026 unless dated otherwise.

## 1. Choose the API: native Tableau REST inside an org, Metadata API between orgs

Use the native REST API for authoring and editing inside one org. Use the Metadata API to move content from one
org to another, because that is the supported org-to-org path (Oct 2026).

| Task | Reliable path |
|---|---|
| Create a dashboard | `POST /services/data/v68.0/tableau/dashboards?minorVersion=10` |
| Edit widgets or layout of an existing dashboard | `GET` then `PATCH /services/data/v68.0/tableau/dashboards/{apiName}?minorVersion=10` |
| Create a visualization | `POST /services/data/v68.0/tableau/visualizations?minorVersion=10` |
| Edit a visualization | `GET` then `PATCH /services/data/v68.0/tableau/visualizations/{apiNameOrId}?minorVersion=10` |
| Register an SDM in a workspace | `POST /services/data/v66.0/tableau/workspaces/{ws}/assets` with `{assetId, assetType: "SemanticModel", assetUsageType: "Referenced"}` |
| Create a workspace | `POST /services/data/v68.0/tableau/workspaces` |
| Edit the SDM itself | Data 360 Connect API, see `../../data360-semantic-layer-toolkit/` |
| Move workspaces, visualizations and dashboards to another org | Metadata API or `sf` CLI with `AnalyticsWorkspace`, `AnalyticsVisualization`, `AnalyticsDashboard`, deployed at `v68.0` (see below) |

**API version (Oct 2026).** Call a visualization with the API version it was saved at, or a newer one;
as of October 2026 that means `v68.0`. A visualization GET returned `422 DOWNGRADE_VERSION_ERROR` on `v64.0`
to `v67.0` and `200` on `v68.0` (2026-10-16).
Visualizations saved at `v67.12` were already inaccessible through a `v67.0` endpoint in August 2026 (2026-08-07).
The body shape in this toolkit, including `minorVersion=10`, was verified at `v67.0` only; there is no evidence yet
about the `v68.0` body shape. Before POSTing generated bodies on `v68.0`, GET an existing `v68.0` visualization and
compare its shape. `scripts/tn_rest.py` takes the path version from `--version` or `TN_API_VERSION` (default
`v68.0`).

**Moving content between orgs (Oct 2026).** A Tableau Next engineer confirmed on 2026-10-05 that only
workspaces, visualizations and dashboards move through the CLI or Metadata API (`AnalyticsWorkspace`,
`AnalyticsVisualization`, `AnalyticsDashboard`). Semantic models cannot be deployed into Companion orgs; share them
from the Home org instead. Change sets work only between a production org and its own sandboxes.
A Metadata API deploy of visualizations failed on `v67.0` and succeeded on `v68.0`; some dashboards still failed
with an error whose server error id ends in `-536900053` (2026-10-15).
Deploy at `v68.0` (`<version>68.0</version>` in `package.xml`, or `--api-version 68.0`), and treat a dashboard
that fails with that server error as a platform bug rather than a payload error.

**Why not the Metadata API for edits inside an org.** `AnalyticsVisualization` and `AnalyticsDashboard` deploys that
re-point an existing visualization to an SDM with `sourceCreation=DataCloud` pass `--dry-run` and then fail at the
finalize/commit step with `UNKNOWN_EXCEPTION` (July 2026). Creating a brand-new visualization by Metadata API
does work, because there is no prior activation state. Other Metadata API limits met on the way:

- `AnalyticsVisualization` has no wildcard retrieve: `*` returns 0 members; name each member.
- There is a daily deploy limit on `AnalyticsVisualization`.
- Deploys are transactional: one failing visualization rolls back the batch.
- Deploy by source path (`sf project deploy start -d force-app/main/default/analyticsVisualizations`); the
  `-m Type:Name` form was mangled by shell word-splitting.
- The semantic model is not a source-deployable metadata type (`SemanticModel` is reported as an unknown type);
  manage it through the Connect API. There is still no native `SemanticModel` Metadata API type; semantic models
  are packaged through Data Kits (Sep 2026).

## 2. Calling the API

Any of these work. Pick one per project and stick to it.

```bash
# sf CLI: always pass the body as a file with the @ prefix
sf api request rest "/services/data/v68.0/tableau/dashboards/My_Dashboard?minorVersion=10" -o "$ORG" > /tmp/dash.json
sf api request rest "/services/data/v68.0/tableau/dashboards/My_Dashboard?minorVersion=10" \
  --method PATCH --body @/tmp/patch.json -o "$ORG"

# curl with the CLI session
export SF_TOKEN=$(sf org auth show-access-token --target-org "$ORG" --json | jq -r .result.accessToken)
export SF_INSTANCE=$(sf org display --target-org "$ORG" --json | jq -r .result.instanceUrl)
curl -s -X POST "$SF_INSTANCE/services/data/v68.0/tableau/visualizations?minorVersion=10" \
  -H "Authorization: Bearer $SF_TOKEN" -H "Content-Type: application/json" -d @viz.json

# or the helper in this toolkit (backs up before every write)
python scripts/tn_rest.py -o "$ORG" get dashboards My_Dashboard > dash.json
```

- Without the `@` prefix, `sf api request rest --body /tmp/x.json` sends the path as a literal string.
- `sf org display` redacts the access token on recent CLI versions; use `sf org auth show-access-token`.
- `sf api request rest ... --method DELETE` fails with `add "mode":"raw" | "formdata" to your body`. Delete
  with curl instead (an explicit empty body, `-b ""`, is reported to work too):

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X DELETE \
  "$SF_INSTANCE/services/data/v68.0/tableau/dashboards/My_Dashboard?minorVersion=10" \
  -H "Authorization: Bearer $SF_TOKEN"
```

## 3. Edit an existing dashboard: GET, strip, PATCH

1. **GET** the live body and save it to `backups/` with a timestamp.
2. **Round-trip test first.** Strip read-only fields (step 4) and PATCH the body back unchanged. Only make real
   edits once that returns 200.
3. **Modify** in code. `widgets` is a map of `widgetName -> definition`. Placements live in
   `layouts[0].pages[].widgets[]` as `{name, row, column, colspan, rowspan}`; omit `id` on new placements.
4. **Strip** before PATCH, or the call fails with `JSON_PARSER_ERROR: Unrecognized field`:
   - top level: `createdBy`, `createdDate`, `lastModifiedBy`, `lastModifiedDate`, `id`, `url`, `permissions`,
     `customViews`;
   - inside every widget's `source`: `label` and `type`.
5. **Keep**: a non-null `widgets` map, the page placements, `layouts[].style`, and `workspaceIdOrApiName`.
   A null widgets map crashes the server with
   `Cannot invoke "java.util.Map.values()" because ... getWidgets() is null`; a minimal PATCH without
   `workspaceIdOrApiName` is rejected.
6. **PATCH** the full body. Treat PATCH as a replacement of `widgets` and `layouts`: always send both complete
   structures, never a delta.

`scripts/tn_rest.py strip dashboards dash.json` applies step 4.

Adding an existing visualization to the first page of a GET body, before the strip:

```python
import json
d = json.load(open("dash.json"))
name = "Net_Sales_by_Region"                       # widget name = visualization apiName
d["widgets"][name] = {"type": "visualization", "name": name, "source": {"name": name},
                      "parameters": {"legendPosition": "Right",
                                     "receiveFilterSource": {"filterMode": "all", "widgetIds": []}},
                      "actions": []}
cols = d["layouts"][0]["columnCount"]              # 48 for generated dashboards, ~130 for UI-created ones
d["layouts"][0]["pages"][0]["widgets"].append(
    {"name": name, "row": 0, "column": 0, "colspan": cols // 2, "rowspan": 30})   # no "id" on new placements
json.dump(d, open("dash_edited.json", "w"))
```

## 4. Edit an existing visualization

Same pattern, different strip list (`templates/readonly_fields_to_strip.json`): remove `url`, `id`, `createdBy`,
`createdDate`, `lastModifiedBy`, `lastModifiedDate`, `permissions`, `sourceVersion`, `workspaceIdOrApiName`,
`dataSource.id`, `dataSource.url`, every `fields.<key>.id`, `view.id`, `view.url`, `view.isOriginal`. A
visualization body uses `workspace: {name, label}`, not `workspaceIdOrApiName`.

## 5. Create a dashboard

Two build paths produce the same final body:

- **One-shot POST** of the complete body (widgets map + `layouts[].style` + pages). Best when every widget body
  is known-good. Template: `templates/dashboard_full.json`.
- **Empty-create, then attach.** POST a minimal dashboard with `widgets: {}` and `layouts: []` (both keys are
  required even when empty, or the server throws a null pointer), create the visualizations, then PATCH the full
  widgets map and layouts. A malformed widget then fails one inspectable PATCH instead of a bulk create.
  Templates: `templates/dashboard_empty_create.json` then `templates/dashboard_full.json`.

Order of work that avoids blank dashboards:

1. Create and open each visualization on its own; confirm it renders data.
2. Create the dashboard **after** that. A dashboard created seconds after its visualizations has cached an
   empty snapshot: the bundle showed `cached: true`, every widget `status: Ok`, nothing rendered. Deleting and
   recreating the dashboard once the visualizations returned data fixed it (`cached: false`).
3. Include the dashboard-level `style.widgetStyle` and the layout-level
   `style: {backgroundColor, cellSpacingX: 4, cellSpacingY: 4, gutterColor}`; without them dashboards rendered
   blank or without gutters.
4. POST bodies reject any `type` field whose value ends in `InputRepresentation` (copied from GET responses or
   older generators). Keep real discriminators such as `visualization` or `SemanticModel`.

## 6. Widget types

Widget `type` values: `visualization`, `metric`, `text`, `filter`, `parameter`, `button`, `container`.
Factories for all of them are in `scripts/gen_viz.py`.

| Widget | Key fields |
|---|---|
| visualization | `source.name` = visualization apiName (optionally `source.id`), `parameters.legendPosition`, `parameters.receiveFilterSource` |
| metric | `source.name` = metric apiName (`_mtc`), `parameters.metricOption.sdmApiName` (+ `sdmId`), `metricOption.layout.componentVisibility {title, value, comparison, chart, details, insights}` |
| filter | `source.name` = SDM apiName, `parameters.filterOption {fieldName, objectName, dataType, selectionType}`; omit `objectName` for a calculated dimension |
| text | `parameters.content` = Quill-style runs `[{attributes:{bold,size,color}, insert:"text"}, {attributes:{align}, insert:"\n"}]`, optional `widgetStyle` for a coloured bar |
| button | `actions[0] = {actionType: "navigate", eventType: "click", parameters.destination {type: "page", target: <page name>}}` |
| container | `parameters.widgetStyle`; list its placement **before** the widgets that sit on it (page order is z-order) |

Every widget that should react to dashboard filters needs
`parameters.receiveFilterSource: {filterMode: "all", widgetIds: []}`.

## 7. Diagnose a blank dashboard

If each visualization shows data when opened directly but the dashboard is blank, the problem is the dashboard
binding or cache, not the SDM:

1. `GET /services/data/v68.0/tableau/dashboards/{name}/bundle` (or `tn_rest.py bundle`). Check `cached`, each
   widget's `status`, and that each widget's source resolves.
2. Compare against the bundle of a known-working dashboard on the same model.
3. If `cached` is true with all widgets `Ok`, delete and recreate the dashboard.
4. Check that the layout and widget style blocks are present (section 5).

## 8. Grid

`layouts[0]` carries `columnCount`, `maxWidth`, `rowHeight`. The generator uses `columnCount: 48`,
`rowHeight: 20`, `maxWidth: 1200`; keep `column + colspan <= columnCount`. Dashboards created in the UI have been
seen with a grid of about 130 columns and a 10 px row height; when editing those, read `columnCount` from the GET
and position widgets on that grid.

## Conflicting guidance

| Topic | Recommended | Other guidance | When the other side applies |
|---|---|---|---|
| API version | The version a visualization was saved at, or newer: `v68.0` as of October 2026, with `?minorVersion=10` for both dashboards and visualizations; the semantic endpoints take no `minorVersion` (Oct 2026). The body shape was verified at `v67.0` only; GET an existing `v68.0` visualization and compare before POSTing. | Superseded: "`v67.0` with `?minorVersion=10` for both dashboards and visualizations", and "GET and PATCH an asset with the same version you created it with". In October 2026 `v64.0` to `v67.0` returned `422 DOWNGRADE_VERSION_ERROR` on visualizations that `v68.0` could read. Mid-2026 builds used `v65.0` for dashboards and `v66.0` for visualizations. | Never call with an older version than the asset was saved at. Keep the v66.0 or v67 body shape only for assets already authored in it. |
| REST or Metadata API | Native REST for authoring and editing inside one org; Metadata API (`AnalyticsWorkspace`, `AnalyticsVisualization`, `AnalyticsDashboard`, at `v68.0`) to move content between orgs (Oct 2026). | Superseded in part: "Native REST, not the Metadata API" for anything bound to a `sourceCreation=DataCloud` SDM. | The REST preference still holds for editing or re-pointing existing visualizations inside an org, because a Metadata API re-point fails at finalize. Semantic models never move by Metadata API; share them from the Home org or package them in a Data Kit. |
| PATCH semantics | Treat dashboard PATCH as replace: send complete `widgets` and `layouts`. | One source calls it a merge. | Never rely on merge; nothing is lost by sending everything. |
| `source.id` on widgets | `source.name` is required; adding `source.id` is accepted and was used on working dashboards (July 2026). | The vendor skill says a widget source must contain only `name` (no `id`, `label`, `type`). | `label` and `type` must go. If a POST rejects `id`, drop it and rely on `name`. |
| Navigation button target | `parameters.destination.target` = the target page's `name` from `layouts[0].pages[]`. | Mid-2026 notes describe the target as a "page GUID". | Probably the same rule: pages created in the UI appear to have GUID-like `name` values, generated pages have readable keys. Read the page `name` from the GET; do not use the page `label`. |
| DELETE | curl with the CLI token. | Passing an explicit empty body (`sf api request rest -X DELETE -b ""`) is reported to satisfy the CLI. | Try it if curl is not available; curl is the path confirmed on dashboards. |

Further mechanics (visualization templates, chart catalog, scripted dashboard patterns): see the Tableau skills (`tableau-next-author`).

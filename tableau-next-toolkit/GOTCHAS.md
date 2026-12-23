# Gotchas

Every Tableau Next failure met so far, with the cause and the fix. Builds ran between June and December 2026.
Semantic-model errors (relationships, formulas, metrics, locks) are in
`../data360-semantic-layer-toolkit/GOTCHAS.md`.

## REST and tooling

| Symptom | Cause | Fix |
|---|---|---|
| `JSON_PARSER_ERROR: Unrecognized field` on dashboard PATCH | Read-only fields from the GET body were sent back. | Strip `createdBy`, `createdDate`, `lastModifiedBy`, `lastModifiedDate`, `id`, `url`, `permissions`, `customViews`, and `label` + `type` inside every widget `source`. `scripts/tn_rest.py strip`. |
| `JSON_PARSER_ERROR` on dashboard POST | A widget `source` carries `label` or `type`. | `source` holds `name` (and optionally `id`) only. |
| `Cannot invoke "java.util.Map.values()" because ... getWidgets() is null` | PATCH or POST without a `widgets` map, or with `widgets: null`. | Always send `widgets` (may be `{}`); on an empty create also send `layouts: []`. |
| Minimal dashboard PATCH rejected | `workspaceIdOrApiName` missing. | Keep it in every dashboard PATCH. Visualizations use `workspace: {name, label}` instead. |
| POST rejected on a field called `type` | Copied bodies carry `"type": "...InputRepresentation"` values. | Remove every `type` whose value ends in `InputRepresentation`; keep real discriminators. |
| `422 DOWNGRADE_VERSION_ERROR` on a visualization call | The API version is older than the version the visualization was saved at. In October 2026 a GET failed on `v64.0` to `v67.0` and returned 200 on `v68.0` (Oct 2026). | Use the saved version or newer: `v68.0?minorVersion=10` as of October 2026 (`TN_API_VERSION` / `--version` in `scripts/tn_rest.py`). The body shape was verified at `v67.0`; GET an existing `v68.0` visualization and compare before POSTing. |
| A visualization saved at `v67.12` cannot be read through a `v67.0` endpoint | Same cause: the endpoint is older than the saved version (Aug 2026). | Call a newer API version (`v68.0` as of October 2026). |
| Metadata API deploy of `AnalyticsVisualization` fails on `v67.0` | The visualizations need a newer API version (Oct 2026). | Deploy at `v68.0`; the same deploy succeeded there. |
| Metadata API deploy of some `AnalyticsDashboard` components still fails at `v68.0` with a server error id | Platform bug, reported 2026-10-15 (Oct 2026). | Not a payload error. Deploy the visualizations, recreate the failing dashboard over REST in the target org, and raise it with the server error id. |
| Semantic model missing after moving dashboards to a Companion org | Semantic models cannot be deployed into Companion orgs; only workspaces, visualizations and dashboards move by CLI or Metadata API (Oct 2026). | Share the model from the Home org. Change sets work only between a production org and its own sandboxes. |
| `sf api request rest` sends the file path as the body | Missing `@`. | `--body @/tmp/body.json`. |
| `add "mode":"raw" \| "formdata" to your body` on DELETE | `sf api request rest` cannot send a body-less DELETE. | Delete with curl and the CLI token (`runbook/dashboards-rest.md` section 2). |
| `sf org display` shows no token | Recent CLI versions redact it. | `sf org auth show-access-token --target-org <alias> --json`. |
| Metadata API deploy passes `--dry-run`, then fails with `UNKNOWN_EXCEPTION` at finalize | Re-pointing an existing `AnalyticsVisualization` to a `sourceCreation=DataCloud` SDM. | Edit through the native REST API, or create a new visualization. The Metadata API remains the supported path for moving content between orgs (`runbook/dashboards-rest.md` section 1). |
| Retrieve of `AnalyticsVisualization:*` returns nothing | No wildcard support for this type. | Name each member. |
| Workspace asset POST fails with `Unrecognized field "name"` or `MISSING_PARAM` | Body must be exactly `{assetId, assetType, assetUsageType}`. | `assetId` = SDM record id (not apiName), `assetType: "SemanticModel"`, `assetUsageType: "Referenced"`. |

## Visualization bodies

| Symptom | Cause | Fix |
|---|---|---|
| Measure filter (e.g. "at least 500,000 sends") rejected: `filter field "X_clc" doesn't match the field definition. Expected "([X_clc])"`, then `invalid "model" value` when you send that (2026-11-11) | A filter on an aggregated measure belongs in `view.viewSpecification.aggregateFilter` and names the field with `expression`, not `model` | `aggregateFilter: {filters: [{fieldKeys: ["F80"], filter: {fields: [{"expression": "([X_clc])"}], operator: "GreaterThanOrEqualTo", values: [n], includeNulls: false}, includeAllValues: true}]}`; base field: `"SUM([Object].[Field])"`. The fieldKey also needs a `style.encodings.fields` entry. `gen_viz.at_least()` |
| `IsNotNull` view filter is stored but the "null" rows still show (2026-11-11) | `includeAllValues: true` switches a view filter off | `includeAllValues: false` with `IsNotNull` / `NotIn`; `gen_viz.exclude()` |
| Table fills only part of its tile; `Invalid value for style fit type of the visualization's table visual specification` for `FitWidth`, `Width`, `Entire`, `FitToWidth`, `Fit` (2026-11-11/12) | A Table layout accepts `Standard` (natural column widths) and `RowHeadersWidth`; the built-in Marketing Intelligence app tables use `RowHeadersWidth` | `style.fit: "RowHeadersWidth"` for a full-width detail table, with `fieldLabels.columns/rows.backgroundColor` `#C9C9C9` for grey headers (as the app does) |
| Continuous day axis (`function: "DateTruncDay"`, `displayCategory: "Continuous"`) rejected with `Value required for [isZeroLineVisible]`, then `[scale]` (2026-11-12) | A date axis entry needs the full axis shape, with a date format instead of a number format | `style.axis.fields.<key>: {isVisible: true, isZeroLineVisible: true, range: {includeZero: false, type: "Auto"}, scale: {format: {dateTemplate: ""}}, ticks: {...Auto}}`; no `headers.fields` entry for that key |
| Two measures on one axis (`MeasureValues` on the shelf, `MeasureNames` on Color) render in default colours although `customColors` lists the measure labels (2026-11-12) | The MeasureNames colour keys are not the display labels | List the colours under the fieldKeys and the measure API names as well (`{"value": "F11"}`, `{"value": "Unique_Open_Rate_clc"}`); the colours then apply |
| A dashboard filter changes the charts but not the metric cards (2026-11-17) | A metric widget only takes filters on fields in its metric's `additionalDimensions`; a filter on a new calculated dimension (or any field not listed) is ignored by every card | Filter on a real dimension and add it to every metric's `additionalDimensions` (GET, append the `tableFieldReference`, PUT). After any filter change, select a value in the browser and check that every card changes, not only that the page renders |
| Bar chart shows "Viewing first 5000 results" | More than 5,000 members (here 13,811 email names) | The server sorts before it cuts: the top bars are the true top (checked against SQL, 2026-11-12). Say "top" in the heading; filters narrow the set |
| Legend and stack order stay alphabetical (Cold, Hot, Warm); a sort `{"type": "Manual", "values": [...]}` fails with `JSON_PARSER_ERROR ... ManualExecutionSaveInputRepresentation is not assignable` (2026-11-11) | Only `Field`, `Nested` and `Alphabetic` sort types exist on the view | Accept alphabetical order, or prefix the values in the data ("1 Hot") when the order matters |
| `Value required for [fonts]` / `[measureValues]` / `[axis]` / `[range]` | Partial `visualSpecification` or `style`. | Send every required key (`runbook/visualizations.md` section 3); generate with `scripts/gen_viz.py`. |
| `<Fx> field key in encodings is not valid. encodings can have only measure fields.` | A dimension listed in `style.encodings.fields`. | Only measures there, even when a dimension is used as Color or Detail. |
| `headers.fields can have only discrete fields` | A colour-only dimension listed in `style.headers.fields`. | Only dimensions on `rows` / `columns`. |
| `encodings style is required for the <field> field.` | A measure used in an encoding has no style entry. | Add `style.encodings.fields.<key> = {"defaults": {"format": {}}}` at minimum. |
| `startToMiddleSteps isn't available with sequential palettes` | Palette steps do not match palette type. | Sequential: `startToEndSteps` only; diverging: `startToMiddleSteps` / `middleToEndSteps` only. |
| Opaque `UNKNOWN_EXCEPTION` with only an ErrorId | Field role mismatch (dimension in a measure slot or the reverse), or an `objectName` set for a calculated measure. | Check roles in the model before POST; leave `objectName` null for calculated fields. |
| Wrong totals from a calculated measure in a chart | Field `function` differs from the measure's `aggregationType`. | Read `aggregationType` from the model; most calculated measures are `UserAgg`. |
| Line chart renders as a filled area | Old v66.0 body (`marks.ALL`) with a Label encoding on the line. | v67 minor 10 shape, Line pane with no encodings, Pixel size 3. |
| Ratio shows `0.11` instead of `11 %` | No percent format exists in the semantic layer. | `* 100` display measure plus `suffix: " %"`; `(%)` in metric labels. Check the base is not already 0-100. |
| Percentage 100 times too high | A display `* 100` measure wrapped a measure that was already a percentage. | Read the base expression before scaling. |
| Map POST: `Value for [positional] not allowed for API version 68.1 - max version is 67.05` (2026-11-08) | `v68.0?minorVersion=10` counts as 68.1; the map `MapPosition` field (`positional.latitudeOrY / longitudeOrX`) is capped at 67.05. | POST and PATCH maps at `/services/data/v67.0/tableau/visualizations?minorVersion=5`. Bars and heatmaps still work at `v68.0?minorVersion=10`. |
| Map POST: `Invalid size range. Set the minimum and maximum values within the range [2, 40]` (2026-11-08) | The `geomap_advanced` template (tableau-next-author skill) writes Size `min 20, max 80`. | `style.encodings.fields.<size key>.size = {isAutomatic: false, type: "Pixel", min: 2, max: 30}`. |
| Map points almost invisible | The template's diverging palette (`start`, pink `middle`, `end`) puts the many small values in the pale middle. | Sequential palette: `{"start": "#8AB6F9", "end": "#032D60", "startToEndSteps": []}`; drop the Label encodings on maps with thousands of points. |
| Viz POST: `The "<label>" ("F5") filter field "<Field>" doesn't match the field definition. Expected "<Object>.<Field>".` (2026-11-08) | A view filter on a **base** field names it without its object. | `filter.fields[].model` = `<Object>.<Field>` for base fields; the bare apiName only for calculated fields. `gen_viz._filters` writes the bare name. |

## Dashboards

| Symptom | Cause | Fix |
|---|---|---|
| Visualizations render alone, dashboard is blank; bundle shows `cached: true` and every widget `Ok` | Dashboard created seconds after its visualizations cached an empty snapshot. | Delete and recreate the dashboard after the visualizations return data. |
| Dashboard blank or without gutters | Missing `style.widgetStyle` or `layouts[].style`. | Include both (templates do). |
| Widget in the JSON but not on the page | Placement outside the grid, overlapping, or widget key and `name` differ. | `column + colspan <= columnCount`; widget map key = widget `name` = placement `name`. |
| KPI card shows a bare number with no title | A Text-mark visualization used as a KPI. | Use a native metric widget bound to a `_mtc` metric. |
| Metric card crashes the metric UI: `Cannot read property 'identifierDimensionReference' of undefined` | The metric has no `insightsSettings.identifyingDimension`. | Fix the metric (semantic-layer toolkit, `runbook/metrics.md`). |
| Filter does not change some widgets | Those widgets are bound to another SDM, or their field path is not reachable from the filter field. | One model per dashboard where possible; check `receiveFilterSource`. |
| Chart shows an implausible single total, or errors with `USER_ILLEGAL_ARGUMENT_RELATIONSHIP_NO_PATH_ERROR` | Its dimension and measure live on objects with no join path. | Remove the chart or rebuild the measure on the object that owns the dimension. |
| Complex multi-hop chart fails even with `queryUnrelatedDataObjects: "Union"` | Unimplemented "Smart Totals V2 Union path" for some bridge-table paths. | Treat as unsupported: simplify the path or skip the chart and flag it. |
| "No results to show" on every widget | The source object has 0 rows, or a DMO mapping has not materialized. | Count rows on the source before building; pick a populated source. |
| "No results to show" only on widgets with a year filter (2026-11-08) | The filter compares `'2026'` with a calculated text dimension built as `STR()` of a Number field, which returns `'2026.000000000000000000'`. | `STR(INT(...))` (semantic-layer toolkit, `runbook/calculated-fields.md`); query the dimension's values before filtering on them. |
| `tn_rest.py bundle` prints "no widgets key" (2026-11-19) | In v68.0 the widgets sit under `dashboard.widgets`; `bundledAssets` (keyed by asset id) carries `type` and `status` | Fixed in `scripts/tn_rest.py`; use the new version |
| Dashboard POST: `Invalid value for The position type of the legend: None` | `legendPosition: "None"` on a visualization widget. | Use `Right` or `Bottom`. |
| Where to open a dashboard | — | `https://<my-domain>.lightning.force.com/tableau/dashboard/<Dashboard_Api_Name>/view`. Reading `document.body.innerText` there (Safari automation) shows "No results to show" and error text per widget, a quick render check after `bundle`, which listed only the semantic model as `OK` (2026-11-08). |

## Copying a dashboard onto another model

Found Nov 2026 in production, moving a 12-page dashboard copy onto a precomputed model.

| Symptom | Cause | Fix |
|---|---|---|
| Repointed chart errors or keeps reading the old model | The chart names the model in `dataSource` and every field by `objectName` / `fieldName`, and again as `<Object>.<Field>` strings in filters and encodings | PATCH the chart with `dataSource: {id, name, type: "SemanticModel"}`, swap `objectName`/`fieldName` per field, and replace the `model` strings everywhere in the body. If any field has no counterpart in the new model, leave the chart on the old one |
| Changing a page's filter also changed other pages, or broke them | Filter, parameter and metric widgets are shared across pages of a dashboard | Give the moved pages their own copies (`<widget>_fast`) bound to the new model and swap the page placements; leave the originals for the pages still on the old model |
| Detail-table column headers changed after the move ("AF Session Id") | Headers are the fields' labels in the model | Set the new model's dimension labels to the old labels (`PUT` the dimension with `label`) |
| A metric card disappears after the move | The card's metric must exist on the new model | Create the metric there first (same filters, time dimension and `insightsSettings`), then point the card at its id |
| Sharing the copy with everyone | | REST: `GET`/`POST /services/data/v67.0/tableau/records/{assetId}/shares` (section below). Before Nov 2026 the UI share dialog, scripted with Playwright, was the only route found ("Conflicting guidance") |
| Screenshot of a page for a render check | | Headless Chromium on the frontdoor URL from `sf org open --url-only -p /tableau/dashboard/<name>/view`; dashboard navigation is buttons and text (`get_by_text("<label>", exact=True)`); `full_page=True` doesn't capture the inner scroll container, scroll with `mouse.wheel` and wait 25–45 s per step |
| Comparing the copy with the original | | Run each chart's own query on both models with the same window, compare rows as sets; mind the 5,000-row limit and chart filters the rebuilt query may drop (consumption runbook, section 5) |

## Dashboard filters, period cards, chart data and sharing (Nov 2026)

Found 9–10 Nov 2026 in a production org, polishing an eight-page map dashboard on one semantic model.

| Symptom | Cause | Fix |
|---|---|---|
| After giving a date filter on one page a default (`initialValues`, e.g. `{"details": {"fieldName": "Order.Order_Created_Date", "operator": "LastNDays", "values": [7]}}`), visualizations on *other* pages fail with "We couldn't display this visualization"; others are silently filtered | A filter's initial value applies to every widget on every page of the dashboard. Widgets with no join path to the filtered object fail; widgets with a path are filtered to it. `receiveFilterSource: {"filterMode": "exclude", "widgetIds": [...]}` on the other widgets did not help, by widget name or by widget id (ids change on every dashboard PATCH). A filter without a default caused no errors | Don't give filters defaults on multi-page dashboards. Put the period in the metric instead (next row), or give the page its own dashboard. A date *parameter* widget (built-in dashboards, row "Metric card shows an all-time total") was not tested here |
| Metric card should show "today" or "last 7 days", but metric widgets have no time range (confirmed in the MCP `edit_dashboard` schema: `metricOption` has only `sdmApiName`, `sdmId`, `layout`, `showForecast`, `metricCardVersion`) | | A metric on the plain count with a metric filter on a calculated period dimension: `filters: [{"fieldName": "Order_Day_clc", "operator": "Equals", "values": ["Today"]}]` (or `In` with several values) and the dimension in `additionalDimensions` (semantic-layer toolkit, `runbook/metrics.md` section 4). Cards then show the period with no dashboard filter |
| Metric card text is small and not bold; no font size or weight setting | Metric widgets offer only Style (background, border, radius, background image) and Actions; `MetricStyle` has no font property (support, 2026-11-10) | Give the card enough width so the label does not truncate, put the unit in the metric label, and add a text widget above a card row if a larger heading is needed |
| Chart widget shows the field header ("Order Date", "Branch") instead of the chart's label | Visualization widgets don't render the visualization label (row "Chart title missing" below); `parameters.isTitleHidden: false` changed nothing | Text widget as heading above the chart |
| A "today" bar chart is an unreadable black block; a "today" map plots every location and shows "Viewing first 5000 results" | A conditional measure such as `COUNTD(IIF(<date> = TODAY, Id, NULL))` returns a row (value 0) for every member that ever had data | Use the plain count measure with a view filter on a period dimension (`Order_Day_clc = 'Today'`), so empty members disappear |
| Sharing a workspace, dashboard or semantic model by script | | `GET /services/data/v67.0/tableau/records/{assetId}/shares` lists `recordAccessMappings`; `POST` the same path with `{"accessRequestItems": [{"userOrGroupId": "005…", "setupObjectType": "analyticsworkspace", "accessType": "viewer", "applicationDomain": "Tableau"}], "sendNotificationToRecipients": false}`. `setupObjectType`: `analyticsworkspace`, `analyticsdashboard`, `analyticsvisualization`, `semanticmodel`; `accessType` `viewer`, `editor` (workspace, model), `owner`. Sharing a workspace also gave viewer on its semantic model; a second share on the model then failed with `DUPLICATE_VALUE` |
| `All Tableau Next Creator permission set licenses are in use` when assigning a Tableau Next permission set | Creator licences exhausted | A viewer only needs a Consumer licence: `TableauUnmeteredUser` ("Tableau Unmetered Consumer") lets the user open dashboards and ask agents, not build. Check `PermissionSetLicense` for `Tableau Next Consumer` counts |
| Safari window screenshot (`screencapture -l <windowId>`) shows an older state of the page, a blank blue frame, or fails with `could not create image from window` | The window is not in front or the display sleeps; window capture returns a stale backing image | Prefer headless Chromium (row "Screenshot of a page" above). For a quick check without a screenshot, count "couldn't display" and "No results" in `document.body.innerText` per tab, and map a failing widget to its name through the `data-name` attribute of the nearest `ANALYTICS_GRID_LAYOUT-GRID-WIDGET` ancestor |

## Dashboard polish: cards, bars, labels, multi-measure charts (19 Nov 2026)

Found building the second delivery of an eight-tab map dashboard in a production org (Chrome/Safari render checks).

| Symptom | Cause | Fix |
|---|---|---|
| Hovering a metric card shows only the title underlined, no description | Metric cards have no description tooltip (checked in the browser, 2026-11-19) | Put the definition in a grey text widget directly under the card |
| Monthly or daily bars on a continuous date axis overlap into blocks | Bar width follows the axis density | Fixed width: `style.marks.panes.size = {"type": "Pixel", "value": 40, "isAutomatic": false}` (2026-11-19) |
| A Text-mark label cuts long text with "..." | Text marks truncate to the cell | Put the text on a row header (dimension on `rows`), which shows it in full |
| Date-typed calculated dimension rejected or shown as a timestamp | The expression returns a datetime | `DATE(DATETRUNC('day', [Object].[Field]))` |
| Several measures on one axis (`MeasureValues`) show repeated measure names, and the legend clashes | `MeasureValues` has no style entry | Add a `style.encodings.fields.MeasureValues` entry (`defaults.format`); `isVisible: false` hides the repeated measure names. `fit: "Entire"` suits long lists (36 bars) in a tall tile |
| Days without data show an empty slot, not 0 | A semantic query returns no row for a member that has no data | A true 0 needs a calendar table in Data 360 |
| A default value on a date-period filter breaks other tabs | Filters are shared across tabs (see "Dashboard filters" above) | No default; the user picks the period |
| Need a dashboard control for an "adjustable X" (years, days) in calculated fields (production, 2026-11-19) | A model parameter (`[Parameters].[X_param]`) has no control by default | Make it `type: "List"` with `allowedValues [{value, displayName}]` (`defaultValue` is a displayName), then add a widget `{"type": "parameter", "name", "label", "actions": [], "parameters": {"isLabelHidden": false, "parameterName": "X_param", "viewType": "list", "widgetStyle": {...}}, "source": {"name": "<model>"}}`; `source.type` is rejected (`Unrecognized field "type"`). The dropdown opens a dialog with the values and a Done button |
| A metric card does not change when the parameter dropdown changes, while charts on the same page do (production, 2026-11-19: premises active 121,843 → 70,544 at X = 1, the metric card stayed at 252,877) | Metric widgets evaluate the metric with the parameter's default value | Show parameter-driven numbers as a Text-mark chart tile (`gen_viz.kpi`), not a metric card; keep metric cards for fixed definitions. This overrides rule 8 for those cards |
| `POST .../tableau/visualizations` returns `{}` with no error (production, 2026-11-19) | The viz was not created | `GET .../visualizations/{name}` before posting again; posting blindly risks a duplicate if the first call did land |
| A chart added to a page's list never appears, and the `PATCH` reports no error (production, 2026-11-19) | A hand-written page layout places extras by fixed index (`extra[0]` to `extra[3]`); a fifth entry is silently skipped. A card moved into a column that the page uses for a chart overlaps it | After every `PATCH`, screenshot the changed pages (rule 11); both bugs were invisible in the API response and obvious on screen |
| A "rate by branch" bar ranking is topped by 100 % bars | Members with one or two records (here a branch with 1 lead, and non-branch accounts assigned as branch) | Rank by the count, or show the rate next to the count; exclude non-branch members (`exclude(body, field, [...])`) |
| A data-quality chart (share without postal code by branch) is 0 % everywhere | The gap does not exist in the data (2 of 289,000 accounts) | Check the measure's total before charting it; a flat-zero chart is noise, so replace it with a KPI or drop it |

## Tableau Next MCP server (`create_visualization`, `edit_dashboard`)

Learned on a live five-dashboard rebuild through the hosted Tableau Next MCP server (live build, Oct 2026).

| Symptom | Cause | Fix |
|---|---|---|
| Bar chart renders alphabetically although `sortIntent: MeasureDescending` was sent; stored `sortOrders` is empty | Any filter on a field that is on a shelf (a Dimension include/exclude on the bar dimension, or a ValueRange on the bar measure) makes the server drop the sort. A DateRange on a field that is not on a shelf keeps it. | Put the filter on a duplicate fieldKey that is not on a shelf (for example `F4` = same measure for the ValueRange, `F5` = same dimension for the exclude). The sort is then stored. Read back `view.viewSpecification.sortOrders` with `get_visualization`. |
| Monthly bars overlap into wide blocks | Bar mark on a continuous `DateTruncMonth` axis. | Use a Line, or `DateTruncMonth` with `displayCategory: Discrete` (a discrete axis fits about 6 bars per half-width card, then scrolls). A DateRange filter on a discrete field is rejected; filter on a separate continuous copy of the date. |
| Widget `borderWidth` and `borderColor` set, but no border shows | `borderEdges: []` draws no edges. | `borderEdges: ["all"]` (or `["top"]`, `["left","right"]`, ...). Built-in dashboards use `["all"]` with `borderRadius` 12-16 for cards. |
| Chart title missing on the dashboard | A visualization widget does not show the visualization label. | Place a text widget (title + grey subtitle) above the chart, both on top of a bordered container widget placed first. |
| Single-number Text visualization shows a small number | Default text size. | Set `widgetStyle.textSize` (for example 28) and `textColor` on the visualization widget. |
| Second line of a short text widget disappears, first line ends in "..." | `parameters.wrap: "wrap"` on a small title/subtitle text widget. | Leave `wrap` unset for short two-line headers; use `wrap: "wrap"` only for long banner text. |
| Metric card shows `0.36` instead of 36 % | Metric cards ignore the Percentage data type of the measure. The data type of a calculated measure cannot be changed once a metric depends on it. | Bind the metric to a `* 100` measure and put `(%)` in the metric label. |
| Metric card shows an all-time total with a mostly flat sparkline | Metric widgets default to all time and have no per-widget time range. | Built-in dashboards hide the sparkline (`componentVisibility.chart: false`, `details: false`) and drive the period with a date parameter widget. Say in a banner what period the cards cover. |
| `edit_visualization` returns opaque `EDIT_OPERATION_FAILED` | Unknown `operationType`. | `changeLabel` with `{"label": ...}` works; follow with `update_visualization` to save. Do not guess other operation names. |
| `edit_dashboard` upsert of an existing widget fails | A persisted widget needs its `id`. | Read ids with `get_dashboard`, or `remove_widget_from_dashboard` and re-add under the same name in the same batch. |

## Tableau Next Data Apps (Dec 2026)

| Symptom | Cause | Fix |
|---|---|---|
| `create_data_app` / `publish_data_app` tools missing in MCP | Data Apps not enabled on the org, or connected to a read-only Tableau Next MCP server. | Enable Tableau Next Data Apps on the org and connect the authoring-enabled MCP server (`runbook/data-apps.md`). |
| `403 INSUFFICIENT_ACCESS` on create or "You do not have permission to deploy UI bundles" on publish | Missing Tableau Next Creator license, Data Apps create/edit user permissions, or UI bundle deploy permission. | Assign Tableau Next Creator (Analyst/Admin) plus the Data Apps and UI bundle deploy user permissions, and workspace edit access. |
| Viewer opens published Data App at `/tableau/dataApp/<name>`, but semantic-model queries fail with `403 API_DISABLED_FOR_ORG` | Published Data Apps execute as the viewer and require `API Enabled` to query semantic models (Dec 2026). | Grant `API Enabled` to viewers (or plan around restricted profiles until GA removes the requirement). |
| External script or link blocked inside a Data App | Data Apps run custom code under strict CSP / Allowed Origins. | Whitelist required external domains in the org's Allowed Origins settings; use only packages from `list_data_app_packages`. |
| Publish fails with `BUILD_FAILED` on description or inline component | Description mentions UI/framework ("a React app") or a component is declared inside a `src/pages/` file. | Write a plain business description of the app's purpose and move custom components to `src/components/`. |

## Three-tab dashboard with shared filters (Dec 2026)

Found 23 Dec 2026 in a sandbox, building an email dashboard (three tabs, four filters) with `v68.0?minorVersion=10`.
Every filter was selected in the browser on every tab, and one date filter was compared with SQL.

| Symptom | Cause | Fix |
|---|---|---|
| Does a date filter reach metric cards when the date is not in `additionalDimensions`? | Yes, if it is the metric's own `timeDimensionReference` | Filter on the metrics' time dimension. With no selection the cards showed all time, equal to the charts. Other filter fields were listed in `additionalDimensions` |
| `Unrecognized field "fontColor"` on a button | The colour is not a direct button parameter | `parameters.widgetStyle: {backgroundColor, borderColor, borderEdges: ["bottom"], borderRadius: 0, borderWidth, fontColor, textStyle: ["bold"]}`. Give each page its own set of tab buttons, so the active one can differ; share the filter widgets |
| Filter shows only side borders, or its label ends in "..." | The tile is too low or too narrow | At `rowHeight` 10 and spacing 2: filter 4 rows, separate 13 px label text widget 6 of 96 columns ("Campaign", "Send date"), `isLabelHidden: true` |
| `Unrecognized field "axis"` on a `layout: "Table"` body | Tables take a smaller style than Vizql charts | Remove `style.axis`, `referenceLines`, `showDataPlaceholder` and `marks.*.isStackingAxisCentered`; add `style.grandTotals` and the fonts `grandTotalLabel` / `grandTotalValues`. Measures are `Discrete`, with the number format in both `encodings.fields` and `headers.fields` |
| Table needs "first send" without one row per date | A date dimension splits the rows | Date field with `role: "Measure"`, `function: "Min"`, `displayCategory: "Discrete"` and its `objectName` |
| Table sort | | `sortOrders.rows: [{"byField": "F5", "order": "Descending"}]` |
| Weekly bars: labels "Week 46, 2026" rotate, and `dateTemplate` ("d MMM") is stored but not rendered, on a header or on an axis | The week format is fixed | Continuous `DateTruncWeek` on a date axis with a fixed bar width (26 px for 17 weeks in a half-width tile): labels thin out and weeks without data show as gaps. For real dates use a calculated label |
| Long category names are cut in horizontal bars, so names that differ only at the end look the same | The label column is about 230 px whatever the tile width; `marks.headers.size` is stored but ignored. An 11 px font gains a few characters | Calculated dimension with a short name, or a table with the full names next to the chart |
| Live number next to a text label is centred or cut off | A Text mark is centred | One-cell Table (`fit: "Standard"`, header hidden) behind a text widget, starting one row above the text |
| Only one funnel bar should differ in colour | | `MeasureNames` on Color with `customColors` listed by field key, API name and label. A 0 bar shows no value label: say "No bar means 0" |

## Reported by others, not tested by us (Dec 2026)

Collected 23 Dec 2026 from Slack and the [release page](https://www.tableau.com/products/new-features). The sources describe the UI; none of it is
confirmed for REST `v68.0`. Test before relying on it.

| Topic | Report | Until tested |
|---|---|---|
| Metric cards and filters | Since the December 2026 release, cards follow every dashboard filter, also on fields missing from the metric; unwanted filters are excluded per card (product team, 2026-12-19) | Keep filter fields in `additionalDimensions` |
| Date filter "All" | Sends nothing to cards, which use the metric's own default period while charts show all time (product team, 2026-12-08). Our cards had no default period and matched the charts | Compare a card with a chart while the filter is on "All" |
| Update Filter action | Runs on a user's click, not on first load (product team, 2026-12-09) | Don't use it to set a default |
| Excluding a filter per widget | Works from "Receive Dashboard Filters" in the UI (product team, 2026-11-16); our REST attempt in November did not | Set it in the UI, GET the body, copy the shape |
| Native chart titles | Generally available; `style.title.isVisible` plus the switch on the dashboard (documentation team, 2026-11-03). The title disappears when a filter leaves the chart empty | Text headings, always on charts that can go empty |
| Page navigation | A native navigation widget highlights the current page (product team, 2026-10-23) | Tab buttons per page |
| Moving a dashboard to an older release | `metricCardVersion` was rejected going from release 264 to 262; removing it fixed it (support, 2026-09-30) | Strip the field when the target is older |
| Diverging table colours | They rescale to the filtered rows, so a poor value can turn green (product team, Aug 2026) | Colour by a calculated band |
| Limits | 2 minutes per query, 100 concurrent queries per org, 5,000 rows, 30-minute cache (support, 2026-10-28) | Few queries per page; split into tabs |
| Emailing a dashboard on a schedule | Not supported (product team, 2026-11-13) | Email a CRM report on a summary object |

## Conflicting guidance

| Topic | Current | Superseded | Source |
|---|---|---|---|
| Sharing by script | REST `GET`/`POST /tableau/records/{assetId}/shares` worked for workspaces and semantic models in a production org (9 Nov 2026). | "No REST API for Tableau Next sharing in the org tested; share dialog in the UI, scripted with Playwright" (Nov 2026, another production org). | Live calls, 2026-11-09; the hosted Tableau Next MCP server also has `add_asset_share` / `list_asset_shares`. If the endpoint 404s in an org, fall back to the UI. |
| Default value on a date filter of a multi-page dashboard | Possible when every widget on every page can reach the date field: a 12-page dashboard runs with `LastNDays 30` (export of 9 Nov 2026, reviewed 23 Dec 2026). | "Don't give filters defaults on multi-page dashboards" (Nov 2026). Still right when any page has a widget without a path to that date: it then fails. | Local dashboard export; the November failure was on unrelated maps. |
| Fix for `DOWNGRADE_VERSION_ERROR` | Use the version the visualization was saved at, or newer: `v68.0` as of October 2026 (Oct 2026). | "Use `v67.0?minorVersion=10` (at least `v66.0`)", with `v65.0` named as the cause. In October 2026 `v67.0` itself returned the error. | |

# Visualizations and KPI widgets

Body structure, required style fields, encodings, and how to show KPIs. Shapes are for
`POST /services/data/v67.0/tableau/visualizations?minorVersion=10` (the "v67 minor 10 shape"). Generate bodies
with `scripts/gen_viz.py` rather than writing them by hand.

**API version (Oct 2026).** Send requests to `v68.0`, or to whatever newer version the visualization was
saved at; `v64.0` to `v67.0` returned `422 DOWNGRADE_VERSION_ERROR` on a visualization that `v68.0` read.
The body shape below was verified at `v67.0` with `minorVersion=10` only. There is no evidence yet about the
`v68.0` body shape, so GET an existing `v68.0` visualization and compare it with this shape before POSTing.

## 1. Body skeleton

```json
{
  "name": "Net_Sales_by_Region",
  "label": "Net Sales by Region",
  "dataSource": {"name": "<SDM apiName>", "label": "<SDM label>", "type": "SemanticModel"},
  "workspace": {"name": "<workspace apiName>", "label": "<workspace label>"},
  "interactions": [],
  "fields": {
    "F1": {"type": "Field", "role": "Dimension", "displayCategory": "Discrete", "fieldName": "Region"},
    "F2": {"type": "Field", "role": "Measure", "displayCategory": "Continuous", "fieldName": "Net_Sales_clc", "function": "UserAgg"}
  },
  "visualSpecification": {
    "columns": ["F1"], "rows": ["F2"],
    "layout": "Vizql", "measureValues": [], "forecasts": {}, "referenceLines": {}, "legends": {},
    "marks": {"fields": {}, "headers": {...}, "panes": {"type": "Bar", "encodings": [...], "isAutomatic": false, "stack": {...}}},
    "style": {...}
  },
  "view": {"label": "default", "name": "Net_Sales_by_Region_default",
           "viewSpecification": {"sortOrders": {...}, "filter": {"filters": []}}}
}
```

Complete, valid examples: `templates/visualization_bar.json`, `visualization_line_multi_series.json`,
`visualization_heatmap.json`.

## 2. Field rules

- `fieldName` is the SDM field apiName **exactly as stored**. Auto-bound fields get unpredictable numeric
  suffixes (`Region` may be stored as `Region5`); read names back from the model GET.
- **Calculated fields are model-level.** Reference them by apiName with no object; if your builder has an
  `objectName` slot, leave it null. Supplying an `objectName` for a calculated measure returned
  `UNKNOWN_EXCEPTION`.
- **`function` must equal the field's SDM `aggregationType`.** Most calculated measures are `UserAgg`; never
  assume `Sum`. A mismatch double-aggregates or fails.
- **The server does no field-role validation.** A Text dimension in a measure slot, or a measure in a dimension
  or date slot, is accepted and then fails at render with an opaque `UNKNOWN_EXCEPTION` and an ErrorId. Check
  each field's role (Dimension / Measure) in the model before building.
- Do not put ID fields on an axis; prefer dimensions with roughly 5 to 50 distinct values.

## 3. Required style fields

The API validates against the complete schema and rejects partial structures. Every key below is required, even
when empty:

| Key | Content | Error when missing or wrong |
|---|---|---|
| `style.fonts` | all 7: `actionableHeaders`, `axisTickLabels`, `fieldLabels`, `headers`, `legendLabels`, `markLabels`, `marks` | `Value required for [fonts]` |
| `style.lines` | all 4: `axisLine`, `fieldLabelDividerLine`, `separatorLine`, `zeroLine` | `Value required for [...]` |
| `style.axis` | `{"fields": {...}}`; one entry per measure on an axis; `{"fields": {}}` for donut or funnel | `Value required for [axis]` |
| `style.encodings.fields` | one entry for **every measure** used in an encoding; **measures only** | `encodings style is required for the <field> field` / `encodings can have only measure fields` |
| `style.headers.fields` | one entry for each dimension on `rows` or `columns` only; not for colour/detail dimensions | `headers.fields can have only discrete fields` |
| `style.marks` | `fields`, `headers`, `panes`; `panes.range` always present (`reverse: true` for bar/funnel, `false` for line/scatter) | `Value required for [range]` |
| `style.fieldLabels`, `shading`, `referenceLines`, `showDataPlaceholder`, `title`, `fit` | as in the templates | `Value required for [...]` |
| `visualSpecification.measureValues`, `layout` (`"Vizql"`), `forecasts`, `referenceLines`, `legends` | empty values allowed; the vendor templates also send `mode: "Visualization"` | `Value required for [measureValues]` |

Palettes: a sequential (2-colour) palette takes only `startToEndSteps`; a diverging (3-colour, has `middle`)
palette takes only `startToMiddleSteps` / `middleToEndSteps`. Mixing gives
`startToMiddleSteps isn't available with sequential palettes`.

## 4. Chart recipes

| Chart | Columns / rows | Pane type | Encodings | Notes |
|---|---|---|---|---|
| Sorted bar | `[F1 dim]` / `[F2 measure]` | `Bar` | Label on a **duplicate** of the measure (`F98`) | Sort with `sortOrders.fields.F1 = {byField: "F2", order: "Descending", type: "Nested"}` |
| Horizontal sorted bar | `[F2 measure]` / `[F1 dim]` | `Bar` | Label on `F98` | The sorted bar with columns and rows swapped (`gen_viz.hbar`). Use it for long category names or more than about 8 categories: vertical bars cut long labels and squeeze in a half-width card (Nov 2026) |
| Side-by-side bar | `[F1, F3]` / `[F2]` | `Bar` | Label on `F98` | Second dimension on columns |
| Multi-series line | `[F1 time dim, F3 series dim]` / `[F2]` | `Line` | none | Pixel size 3, `showMarkLabels: false`, axis `includeZero: false` |
| Heatmap | `[F2 dim]` / `[F1 dim]` | `Bar` | Color + Label on the measure | Continuous palette on the measure's encoding style; legend on the measure |
| Single number | none / none | `Text` | Label on `F98` | Does not show its title on a dashboard; use a metric widget instead |

**Line charts rendered as filled area.** With the older v66.0 body (`marks.ALL`, `style.allHeaders`), Line
charts were automatically re-rendered as filled Area charts (July 2026). Rebuilding them in the v67 minor 10
shape, with no Label encoding on the line pane and a fixed Pixel size, fixed it.

Filters inside a visualization go in `view.viewSpecification.filter.filters[]`:

```json
{"fieldKeys": ["F4"],
 "filter": {"fields": [{"model": "Channel"}], "operator": "In", "values": ["Web", "Store"], "includeNulls": false},
 "includeAllValues": false}
```

`model` is the field apiName for calculated dimensions; the field must also be defined in `fields` (as `F4`).

## 5. Number formats and percentages

Formats live in `numberFormatInfo {decimalPlaces, displayUnits, includeThousandSeparator, negativeValuesFormat,
prefix, suffix, type: "Number"}` under the axis and encoding style of each measure.

**There is no percent format in the semantic layer.** A calculated measure that returns a 0-1 ratio shows as
`0.11`, on metric cards and in visualizations. `semanticDataType` rejects `Percent`, `Percentage`, `Rate` and
`Ratio` (`Invalid Data Type`), metric widgets inherit the measure's format and have no format field of their
own, and `numberFormatInfo` cannot scale by 100. The fix:

1. Create a display measure in the SDM: `[My_Ratio_clc] * 100` (a calculated measure can reference another).
2. Bars and lines: use the display measure with `suffix: " %"`.
3. Metric cards: bind a metric to the display measure and put `(%)` in the metric label.

**Do not double-scale.** Read the base measure's expression first. Some "rates" are already authored as 0-100
(for example `(a - b) * 100 / b`); wrapping those in `* 100` showed `0.11 %` as `11 %`. Only scale genuine 0-1
fractions such as `COUNTD(x) / COUNTD(y)`. For a measure already on a 0-100 scale, bind it directly (or through an
identity display measure `[Pct_clc] * 1.0`) and still put `(%)` in the label.

## 6. KPI cards: use native metric widgets

On a polished dashboard every KPI card that needs a visible title must be a native `metric` widget bound to a
semantic metric (`_mtc`). A single-number Text-mark visualization placed on a dashboard **does not render its
title**: it shows a bare number such as `3.8` with no label. A metric widget shows title, value, comparison and
mini trend.

Requirements for a metric widget to work:

- the metric exists on the same SDM (`metricOption.sdmApiName`) and has a time dimension (every metric needs
  one; see the semantic-layer toolkit, `runbook/metrics.md`);
- the metric's `insightsSettings.identifyingDimension` is set, or the metric UI crashes on load with
  `Cannot read property 'identifierDimensionReference' of undefined`;
- the label carries the unit (`(%)`, `(min)`, currency), because the card cannot add a suffix.

Use `componentVisibility` to hide the mini chart or comparison on dense rows (`show_chart=False` in
`w_metric`).

## Conflicting guidance

| Topic | Recommended | Other guidance | When the other side applies |
|---|---|---|---|
| Body shape | v67 minor 10: `marks.headers` + `marks.panes`, `style.headers`, `layout: "Vizql"`, filters under `view.viewSpecification.filter.filters`. | A v66.0 generator (mid-2026) used `marks.ALL`, `style.allHeaders` and `view.viewSpecification.filters`; it POSTed successfully. | Only to read or minimally edit assets created in that shape. New Line charts in the old shape rendered as filled area. |
| KPI as a visualization | Native metric widget. | Text-mark single-number visualizations (`kpi()` in the generator). | Inside a visualization-only context (no dashboard), or where no time dimension exists for a metric. |

**Maps (2026-11-08).** Generate with the tableau-next-author skill
(`scripts/apply_viz_template.py --template geomap_advanced --latitude <lat> --longitude <lon> --measure <m>
--label-dim <d>`), then fix three things before POSTing: remove the Label encodings (keys `F2` and `F4`) on maps
with many points, set the Size range inside `[2, 40]`, and replace the diverging palette with a sequential one.
POST at `v67.0?minorVersion=5` (`positional` is capped at 67.05). Latitude and longitude must be numeric
**dimensions** in the model; Tableau Next does not geocode postcodes or city names, so join a postcode reference
with coordinates (semantic-layer toolkit `GOTCHAS.md`). A worked build of six CRM maps plus an index map with
year filters is the source of these steps.

Chart catalog with more templates (donut, funnel, scatter, dot matrix, map, flow/Sankey, radial), the tested
combination list and the full validation checklist: see the Tableau skills (`tableau-next-author`, `references/chart-catalog.md` and
`references/troubleshooting.md`).

# Templates

All bodies use `{{PLACEHOLDER}}` values. Replace every placeholder with the exact apiName stored in the org
(read it back from `GET /ssot/semantic/models/{model}`; never guess a suffix).

| File | Endpoint | Notes |
|---|---|---|
| `visualization_bar.json` | `POST /services/data/v68.0/tableau/visualizations?minorVersion=10` | Sorted bar with a Label encoding on a duplicated measure (`F98`). |
| `visualization_line_multi_series.json` | same | One line per value of the series dimension (`F3`). No Label encoding, Pixel-size line. |
| `visualization_heatmap.json` | same | Two dimensions + measure as colour (Bar mark, Color + Label on the measure). |
| `dashboard_empty_create.json` | `POST /services/data/v68.0/tableau/dashboards?minorVersion=10` | Step 1 of empty-create then attach. `widgets: {}` and `layouts: []` must be present. |
| `dashboard_full.json` | `POST` (one shot) or `PATCH .../dashboards/{name}` (attach) | Two pages, title bar, tab buttons, filter, three metric cards (with / without / delta), caveat banner, three viz widgets. |
| `workspace_asset_register.json` | `POST /services/data/v66.0/tableau/workspaces/{ws}/assets` | Registers an SDM in a workspace. `assetId` is the SDM record id, not its apiName. |
| `readonly_fields_to_strip.json` | reference | What to remove from a GET body before PATCH, per resource type. |

The visualization and dashboard templates were generated with `scripts/gen_viz.py`; regenerate rather than
hand-edit when you need another chart.

The API path version is `v68.0` as of October 2026; use the version a visualization was saved at, or newer
(Oct 2026).
The template bodies have the shape verified at `v67.0` with `minorVersion=10`; GET an existing `v68.0`
visualization and compare before POSTing them on `v68.0`.

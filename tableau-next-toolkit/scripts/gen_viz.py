#!/usr/bin/env python3
"""Tableau Next visualization and dashboard body generator (body shape: v67.0, minorVersion=10).

Builds request bodies for
    POST /services/data/<version>/tableau/visualizations?minorVersion=10
    POST /services/data/<version>/tableau/dashboards?minorVersion=10
bound to a Data 360 Semantic Data Model (SDM). This module only writes bodies; the API
path version is chosen by the caller (tn_rest.py defaults to v68.0, env TN_API_VERSION).
Use the version a visualization was saved at, or newer (v68.0 as of October 2026).

The body shape was verified at v67.0 with minorVersion=10 only. Before POSTing generated
bodies on v68.0, GET an existing v68.0 visualization and compare its shape.

Payload shape: marks.headers + marks.panes, style.headers, layout "Vizql", and
view.viewSpecification.filter.filters. The older v66.0 shape (marks.ALL, style.allHeaders)
still POSTs on some orgs but Line charts built with it were re-rendered as filled Area
charts (July 2026), so do not use it for new work.

Library use:
    import gen_viz as g
    g.MODEL = "Sales_SDM"; g.WORKSPACE = "Sales_Workspace"
    body = g.bar("Net Sales by Region", "Net_Sales_by_Region", "Region", "Net_Sales_clc")
    line = g.bar("Net Sales Trend", "Net_Sales_Trend", "Order_Month_clc", "Net_Sales_clc",
                 dims2="Channel", mark="Line")
    heat = g.heatmap("Orders by Region x Channel", "Orders_Heatmap", "Region", "Channel", "Orders_clc")

CLI:
    python gen_viz.py bar     --model M --workspace W --label L --name N --dim D --measure X [--group-dim G] [--line] -o out.json
    python gen_viz.py heatmap --model M --workspace W --label L --name N --row-dim R --col-dim C --measure X -o out.json
    python gen_viz.py kpi     --model M --workspace W --label L --name N --measure X -o out.json

Field names are SDM field apiNames exactly as stored (read them back from
GET /ssot/semantic/models/{model}); calculated fields need no object prefix.
"""
import argparse
import json
import sys

MODEL = "My_SDM"
WORKSPACE = "My_Workspace"

FONT_KEYS = ["actionableHeaders", "axisTickLabels", "fieldLabels", "headers",
             "legendLabels", "markLabels", "marks"]
LINE_KEYS = ["axisLine", "fieldLabelDividerLine", "separatorLine", "zeroLine"]


def _fonts():
    return {k: {"color": "#0250D9" if k == "actionableHeaders" else "#2E2E2E", "size": 13}
            for k in FONT_KEYS}


def _lines():
    return {k: {"color": "#C9C9C9"} for k in LINE_KEYS}


def _num_fmt(dp=2, suffix=""):
    return {"decimalPlaces": dp, "displayUnits": "Auto",
            "includeThousandSeparator": True, "negativeValuesFormat": "Auto",
            "prefix": "", "suffix": suffix, "type": "Number"}


def _axis_entry(dp=2, suffix="", include_zero=True):
    return {"isVisible": True, "isZeroLineVisible": True,
            "range": {"includeZero": include_zero, "type": "Auto"},
            "scale": {"format": {"numberFormatInfo": _num_fmt(dp, suffix)}},
            "ticks": {"majorTicks": {"type": "Auto"}, "minorTicks": {"type": "Auto"}}}


def _enc_entry(dp=2, suffix=""):
    return {"defaults": {"format": {"numberFormatInfo": _num_fmt(dp, suffix)}}}


def _header_field_entry():
    return {"hiddenValues": [], "isVisible": True, "showMissingValues": False}


def _panes_style(chart):
    if chart == "line":
        # Thin unfilled line: fixed Pixel size, no mark labels.
        return {"color": {"color": ""}, "isAutomaticSize": False, "isStackingAxisCentered": False,
                "label": {"canOverlapLabels": False, "marksToLabel": {"type": "All"}, "showMarkLabels": False},
                "range": {"reverse": False},
                "size": {"isAutomatic": False, "type": "Pixel", "value": 3}}
    reverse = chart == "bar"
    return {"color": {"color": ""}, "isAutomaticSize": True, "isStackingAxisCentered": False,
            "label": {"canOverlapLabels": False, "marksToLabel": {"type": "All"}, "showMarkLabels": True},
            "range": {"reverse": reverse},
            "size": {"isAutomatic": True, "type": "Percentage", "value": 75}}


def _headers_style(reverse):
    return {"color": {"color": ""}, "isAutomaticSize": True,
            "label": {"canOverlapLabels": False, "marksToLabel": {"type": "All"}, "showMarkLabels": False},
            "range": {"reverse": reverse},
            "size": {"isAutomatic": True, "type": "Pixel", "value": 13}}


def _base_style(chart, axis_fields=None, encoding_fields=None, header_fields=None):
    """Every key here is required by the API, even when empty."""
    fit = "Standard" if chart == "text" else "Entire"
    banding = chart == "bar"
    shading = {"backgroundColor": "#FFFFFF",
               "banding": {"rows": {"color": "#E5E5E5"}} if banding else {}}
    return {
        "axis": {"fields": axis_fields or {}},
        "encodings": {"fields": encoding_fields or {}},
        "fieldLabels": {"columns": {"showDividerLine": False, "showLabels": True},
                        "rows": {"showDividerLine": False, "showLabels": True}},
        "fit": fit,
        "fonts": _fonts(),
        "headers": {"columns": {"mergeRepeatedCells": True, "showIndex": False},
                    "fields": header_fields or {},
                    "rows": {"mergeRepeatedCells": True, "showIndex": False}},
        "lines": _lines(),
        "marks": {"fields": {}, "headers": _headers_style(chart == "bar"), "panes": _panes_style(chart)},
        "referenceLines": {},
        "shading": shading,
        "showDataPlaceholder": False,
        "title": {"isVisible": True},
    }


def _dim(field):
    return {"type": "Field", "displayCategory": "Discrete", "role": "Dimension", "fieldName": field}


def _measure(field, function="UserAgg"):
    """function must equal the SDM aggregationType of the field (UserAgg for most calc measures)."""
    return {"type": "Field", "displayCategory": "Continuous", "role": "Measure",
            "fieldName": field, "function": function}


def _filters(fields, filt, first_key=4):
    """filt = (fieldName, [values]) or a list of such tuples. Adds discrete filter fields."""
    view_filters = []
    if not filt:
        return view_filters
    filts = [filt] if isinstance(filt[0], str) else list(filt)
    for i, (fn, vals) in enumerate(filts):
        fk = f"F{first_key + i}"
        fields[fk] = _dim(fn)
        view_filters.append({"fieldKeys": [fk],
                             "filter": {"fields": [{"model": fn}], "operator": "In",
                                        "values": vals, "includeNulls": False},
                             "includeAllValues": False})
    return view_filters


def _wrap(name, label, fields, visual_spec, view_filters=None, sort_orders=None):
    return {
        "name": name,
        "label": label,
        "dataSource": {"name": MODEL, "label": MODEL, "type": "SemanticModel"},
        "workspace": {"name": WORKSPACE, "label": WORKSPACE},
        "interactions": [],
        "fields": fields,
        "visualSpecification": visual_spec,
        "view": {"label": "default", "name": f"{name}_default",
                 "viewSpecification": {
                     "sortOrders": sort_orders or {"columns": [], "fields": {}, "rows": []},
                     "filter": {"filters": view_filters or []}}},
    }


def _marks(pane_type, encodings):
    return {"fields": {},
            "headers": {"encodings": [], "isAutomatic": True, "type": "Text",
                        "stack": {"isAutomatic": True, "isStacked": False}},
            "panes": {"encodings": encodings, "isAutomatic": not encodings, "type": pane_type,
                      "stack": {"isAutomatic": True, "isStacked": False}}}


def bar(label, name, dim, measure, dims2=None, mark="Bar", dp=2, suffix="",
        sort_desc=True, filt=None, function="UserAgg"):
    """Bar or Line chart. dim = column dimension, measure = row measure,
    dims2 = optional second dimension (side-by-side bars, or one line per value),
    filt = (fieldName, [values]) or list of tuples."""
    is_line = mark == "Line"
    fields = {"F1": _dim(dim), "F2": _measure(measure, function)}
    columns, hdr_f = ["F1"], {"F1": _header_field_entry()}
    axis_f = {"F2": _axis_entry(dp, suffix, include_zero=not is_line)}
    enc_f = {"F2": _enc_entry(dp, suffix)}
    if dims2:
        fields["F3"] = _dim(dims2)
        columns.append("F3")
        hdr_f["F3"] = _header_field_entry()
    view_filters = _filters(fields, filt)
    if is_line:
        encodings = []  # a Label encoding on a Line can render as filled area
    else:
        fields["F98"] = _measure(measure, function)  # duplicate measure for the Label encoding
        enc_f["F98"] = _enc_entry(dp, suffix)
        encodings = [{"fieldKey": "F98", "type": "Label"}]
    vs = {"columns": columns, "rows": ["F2"], "forecasts": {}, "layout": "Vizql", "legends": {},
          "marks": _marks("Line" if is_line else "Bar", encodings),
          "measureValues": [], "referenceLines": {},
          "style": _base_style("line" if is_line else "bar", axis_f, enc_f, hdr_f)}
    sort_orders = None
    if not is_line and sort_desc:
        sort_orders = {"columns": [], "rows": [],
                       "fields": {"F1": {"byField": "F2", "order": "Descending", "type": "Nested"}}}
    return _wrap(name, label, fields, vs, view_filters, sort_orders)


def hbar(*args, **kw):
    """Horizontal bar: same arguments as bar(); dimension on rows (readable long labels), measure on columns."""
    body = bar(*args, **kw)
    vs = body["visualSpecification"]
    vs["columns"], vs["rows"] = vs["rows"], vs["columns"]
    return body


def _walk_formats(node, fn):
    if isinstance(node, dict):
        if "numberFormatInfo" in node:
            fn(node["numberFormatInfo"])
        for v in node.values():
            _walk_formats(v, fn)
    elif isinstance(node, list):
        for v in node:
            _walk_formats(v, fn)


def house_style(body, color=None, compact=False, scroll=False, hide_field_labels=True):
    """Finish a generated body so it reads as designed (runbook/design-patterns.md section 8).
    color = one deliberate mark colour (ignored when a Color encoding owns the palette);
    compact = NumberShort (1.2M) on axes and labels of Number measures; scroll = fit Standard, so more than about
    12 categories keep normal bar height and scroll; hide_field_labels = drop the field-name header ("Market Label")
    that repeats the chart heading."""
    vs = body["visualSpecification"]
    st = vs["style"]
    if hide_field_labels:
        st["fieldLabels"] = {"columns": {"showDividerLine": False, "showLabels": False},
                             "rows": {"showDividerLine": False, "showLabels": False}}
    if color and not any(e["type"] == "Color" for e in vs["marks"]["panes"].get("encodings", [])):
        st["marks"]["panes"]["color"] = {"color": color}
    if compact:
        def short(nf):
            if nf.get("type") == "Number":
                nf.update({"type": "NumberShort", "decimalPlaces": 1})
        _walk_formats(st, short)
    if scroll:
        st["fit"] = "Standard"
    return body


def exclude(body, field, values=None):
    """Hide dimension values (NotIn) or, with values=None, empty values (IsNotNull). The filter sits on a duplicate
    fieldKey that is not on a shelf: a filter on a shelf field makes the server drop the sort (GOTCHAS.md)."""
    k = f"F{70 + len(body['view']['viewSpecification']['filter']['filters'])}"
    body["fields"][k] = _dim(field)
    f = ({"fields": [{"model": field}], "operator": "NotIn", "values": list(values), "includeNulls": False}
         if values else {"fields": [{"model": field}], "operator": "IsNotNull", "values": [], "includeNulls": False})
    body["view"]["viewSpecification"]["filter"]["filters"].append(  # includeAllValues true switches the filter off
        {"fieldKeys": [k], "filter": f, "includeAllValues": False})
    return body


def at_least(body, measure, value, function="UserAgg"):
    """Leave out categories whose measure is below value (HAVING). Goes in view.aggregateFilter with an `expression`
    ("([Calc_clc])" for a calculated measure, "SUM([Object].[Field])" for a base field), never in the normal filter
    list, and its fieldKey needs an encodings style entry."""
    k = "F80"
    body["fields"][k] = _measure(measure, function)
    body["visualSpecification"]["style"]["encodings"]["fields"][k] = _enc_entry(0)
    expr = f"([{measure}])" if function == "UserAgg" else f"{function.upper()}([{measure}])"
    body["view"]["viewSpecification"]["aggregateFilter"] = {"filters": [
        {"fieldKeys": [k], "filter": {"fields": [{"expression": expr}], "operator": "GreaterThanOrEqualTo",
                                      "values": [value], "includeNulls": False}, "includeAllValues": True}]}
    return body


def stacked_hbar(label, name, dim, measure, stack_dim, colors, dp=0):
    """Horizontal bars per dim, stacked by stack_dim, sorted by the total, scrolling.
    colors = [(value, "#hex"), ...] fixed per stack value (Color encoding with customColors)."""
    body = house_style(hbar(label, name, dim, measure, dp=dp), scroll=True)
    vs = body["visualSpecification"]
    body["fields"]["F3"] = _dim(stack_dim)
    vs["marks"]["panes"]["encodings"].append({"fieldKey": "F3", "type": "Color"})
    vs["marks"]["panes"]["isAutomatic"] = False
    vs["marks"]["panes"]["stack"] = {"isAutomatic": True, "isStacked": True}
    vs["legends"] = {"F3": {"isVisible": True, "position": "Top", "title": {"isVisible": False}}}
    vs["style"]["encodings"]["fields"]["F3"] = {
        "colors": {"customColors": [{"color": c, "value": v} for v, c in colors],
                   "palette": {"colors": [], "type": "Custom"}, "type": "Discrete"}, "defaults": {"format": {}}}
    return body


def heatmap(label, name, row_dim, col_dim, measure, dp=0, suffix="", filt=None, function="UserAgg"):
    """Two dimensions + one measure as colour intensity (Bar mark + Color and Label encodings)."""
    fields = {"F1": _dim(row_dim), "F2": _dim(col_dim), "F3": _measure(measure, function)}
    hdr_f = {"F1": _header_field_entry(), "F2": _header_field_entry()}
    enc_f = {"F3": {**_enc_entry(dp, suffix),
                    "colors": {"palette": {"start": "#5867E8", "end": "#FF906E", "startToEndSteps": []},
                               "type": "Continuous"}}}
    view_filters = _filters(fields, filt)
    vs = {"columns": ["F2"], "rows": ["F1"], "forecasts": {}, "layout": "Vizql",
          "legends": {"F3": {"isVisible": True, "position": "Right", "title": {"isVisible": True}}},
          "marks": _marks("Bar", [{"fieldKey": "F3", "type": "Color"}, {"fieldKey": "F3", "type": "Label"}]),
          "measureValues": [], "referenceLines": {},
          "style": _base_style("bar", {}, enc_f, hdr_f)}
    return _wrap(name, label, fields, vs, view_filters)


def kpi(label, name, measure, dp=1, suffix="", function="UserAgg"):
    """Single-number Text-mark viz. It does NOT show its title when placed on a dashboard;
    prefer a native metric widget (w_metric) for titled KPI cards."""
    fields = {"F2": _measure(measure, function), "F98": _measure(measure, function)}
    vs = {"columns": [], "rows": [], "forecasts": {}, "layout": "Vizql", "legends": {},
          "marks": _marks("Text", [{"fieldKey": "F98", "type": "Label"}]),
          "measureValues": [], "referenceLines": {},
          "style": _base_style("text", encoding_fields={"F98": _enc_entry(dp, suffix)})}
    return _wrap(name, label, fields, vs)


# ---------------------------------------------------------------------------
# Dashboard widgets. Placement order on a page controls z-order: place a
# container before the widgets that sit on top of it.
# ---------------------------------------------------------------------------

def _rfs():
    return {"filterMode": "all", "widgetIds": []}


def _runs(text, bold=True, size="16px", align="left", color=None):
    attrs = {"bold": bold, "size": size}
    if color:
        attrs["color"] = color
    return [{"attributes": attrs, "insert": text, "rules": []},
            {"attributes": {"align": align}, "insert": "\n", "rules": []}]


def w_text(name, text, bg=None, fg=None, bold=True, size="16px", align="center", content=None):
    """Title bar, section header or info banner (Quill-style rich text)."""
    p = {"conditionalFormattingRules": [],
         "content": content if content is not None else _runs(text, bold, size, align, fg),
         "receiveFilterSource": _rfs()}
    if bg is not None:
        p["widgetStyle"] = {"backgroundColor": bg, "borderColor": bg,
                            "borderEdges": [], "borderRadius": 0, "borderWidth": 1}
    return {"type": "text", "name": name, "parameters": p, "actions": []}


def w_container(name, bg="#ffffff", border="#cccccc", radius=8, width=1, edges=("all",)):
    return {"type": "container", "name": name, "actions": [],
            "parameters": {"widgetStyle": {"backgroundColor": bg, "borderColor": border,
                                           "borderEdges": list(edges), "borderRadius": radius,
                                           "borderWidth": width}}}


def w_filter(name, label, field, obj=None, dtype="Text", selection="multiple", model=None, model_id=None):
    """List filter. obj = owning SDM data object for a physical field; omit for a calculated dimension.
    A filter only slices widgets bound to the same SDM."""
    fo = {"dataType": dtype, "fieldName": field, "selectionType": selection}
    if obj:
        fo["objectName"] = obj
    w = {"type": "filter", "name": name, "label": label, "actions": [],
         "parameters": {"filterOption": fo, "isLabelHidden": False,
                        "receiveFilterSource": _rfs(), "viewType": "list"},
         "source": {"name": model or MODEL}}
    if model_id:
        w["source"]["id"] = model_id
    return w


def w_metric(name, metric_api, metric_id=None, model_api=None, model_id=None,
             show_chart=True, show_comparison=True, show_details=True):
    """Native KPI card bound to a semantic metric (_mtc): title + value + comparison + mini trend."""
    w = {"type": "metric", "name": name, "actions": [],
         "parameters": {"metricOption": {"layout": {"componentVisibility": {
                            "comparison": show_comparison, "insights": False, "details": show_details,
                            "title": True, "value": True, "chart": show_chart}},
                            "sdmApiName": model_api or MODEL, "sdmId": model_id},
                        "receiveFilterSource": _rfs()},
         "source": {"name": metric_api}}
    if metric_id:
        w["source"]["id"] = metric_id
    return w


def w_button(name, text, dest_page, fontsize=15):
    """Tab button. dest_page = the target page's `name` key."""
    return {"type": "button", "name": name,
            "actions": [{"actionType": "navigate", "eventType": "click",
                         "parameters": {"destination": {"target": dest_page, "type": "page"}}}],
            "parameters": {"alignmentX": "center", "alignmentY": "center",
                           "fontSize": fontsize, "text": text}}


def w_viz(name, viz_id=None, legend="Right"):
    """Widget that shows an existing visualization (widget name = viz apiName)."""
    w = {"type": "visualization", "name": name, "actions": [],
         "parameters": {"legendPosition": legend, "receiveFilterSource": _rfs()},
         "source": {"name": name}}
    if viz_id:
        w["source"]["id"] = viz_id
    return w


def dashboard_multi(label, name, widget_defs, pages, workspace=None, column_count=48):
    """widget_defs = list of w_* dicts.
    pages = [{"key": "overview", "label": "Overview",
              "widgets": [(widget_name, (column, row, colspan, rowspan)), ...]}, ...]."""
    page_objs = [{"name": pg["key"], "label": pg["label"],
                  "widgets": [{"name": n, "column": c, "row": r, "colspan": cs, "rowspan": rs}
                              for n, (c, r, cs, rs) in pg["widgets"]]}
                 for pg in pages]
    return {
        "label": label, "name": name,
        "workspaceIdOrApiName": workspace or WORKSPACE,
        "style": {"widgetStyle": {"backgroundColor": "#ffffff", "borderColor": "#cccccc",
                                  "borderEdges": [], "borderRadius": 4, "borderWidth": 1}},
        "widgets": {w["name"]: w for w in widget_defs},
        "layouts": [{"name": "default", "label": "default",
                     "columnCount": column_count, "maxWidth": 1200, "rowHeight": 20,
                     "style": {"backgroundColor": "#ffffff", "cellSpacingX": 4,
                               "cellSpacingY": 4, "gutterColor": "#f3f3f3"},
                     "pages": page_objs}],
    }


def dashboard(label, name, layout, workspace=None):
    """Single-page dashboard of visualizations. layout = [(viz_name, (col, row, colspan, rowspan)), ...]."""
    return dashboard_multi(label, name, [w_viz(n) for n, _ in layout],
                           [{"key": "page1", "label": "Overview", "widgets": layout}], workspace)


def _cli():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("kind", choices=["bar", "heatmap", "kpi"])
    ap.add_argument("--model", required=True)
    ap.add_argument("--workspace", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--measure", required=True)
    ap.add_argument("--dim")
    ap.add_argument("--group-dim")
    ap.add_argument("--row-dim")
    ap.add_argument("--col-dim")
    ap.add_argument("--line", action="store_true")
    ap.add_argument("--decimals", type=int, default=2)
    ap.add_argument("--suffix", default="")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    global MODEL, WORKSPACE
    MODEL, WORKSPACE = a.model, a.workspace
    if a.kind == "bar":
        if not a.dim:
            sys.exit("--dim is required for bar")
        body = bar(a.label, a.name, a.dim, a.measure, dims2=a.group_dim,
                   mark="Line" if a.line else "Bar", dp=a.decimals, suffix=a.suffix)
    elif a.kind == "heatmap":
        if not (a.row_dim and a.col_dim):
            sys.exit("--row-dim and --col-dim are required for heatmap")
        body = heatmap(a.label, a.name, a.row_dim, a.col_dim, a.measure, dp=a.decimals, suffix=a.suffix)
    else:
        body = kpi(a.label, a.name, a.measure, dp=a.decimals, suffix=a.suffix)
    with open(a.out, "w") as f:
        json.dump(body, f, indent=2)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    _cli()

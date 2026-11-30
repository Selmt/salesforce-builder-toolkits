#!/usr/bin/env python3
"""Worked example: a two-tab service dashboard with a KPI triple, built from gen_viz.

Writes request bodies to ./out/ only; nothing is sent to an org. POST them in this order:
    1. out/viz_*.json   -> POST /services/data/v68.0/tableau/visualizations?minorVersion=10
    2. open each visualization and confirm it renders
    3. out/dashboard.json -> POST /services/data/v68.0/tableau/dashboards?minorVersion=10

The bodies use the shape verified at v67.0 with minorVersion=10; on v68.0, GET an existing
visualization first and compare its shape before posting.

Field and metric names are those of the generic Case_Service_SDM described in README.md.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))
import gen_viz as g  # noqa: E402

g.MODEL = "Case_Service_SDM"
g.WORKSPACE = "Service_Analytics"
os.makedirs("out", exist_ok=True)

vizzes = {
    "Response_Time_Trend_Split": g.bar(
        "Agent response time (min), AI-assisted vs not, by month", "Response_Time_Trend_Split",
        "Session_Month_clc", "Avg_Response_Time_min_clc", dims2="AI_Assisted_Session_clc",
        mark="Line", dp=1),
    "Feature_Mix_by_Region": g.bar(
        "AI feature mix by region", "Feature_Mix_by_Region",
        "Region", "AI_Sessions_clc", dims2="AI_Feature_Bucket_clc", dp=0),
    "Feature_Hotspots": g.heatmap(
        "AI sessions by region and feature", "Feature_Hotspots",
        "Region", "AI_Feature_Bucket_clc", "AI_Sessions_clc"),
    "CSAT_by_Case_Type": g.bar(
        "CSAT by case type", "CSAT_by_Case_Type", "Case_Type", "Avg_CSAT_clc", dp=2),
}
for name, body in vizzes.items():
    with open(f"out/viz_{name}.json", "w") as f:
        json.dump(body, f, indent=2)

widgets = [
    g.w_text("title", "Service performance with AI assistance", bg="#032D60", fg="#FFFFFF", size="20px"),
    g.w_button("tab_overview", "Overview", "overview"),
    g.w_button("tab_features", "Features", "features"),
    g.w_filter("f_region", "Region", "Region", obj="Case"),
    g.w_metric("rt_ai", "Avg_Response_Time_AI_mtc"),
    g.w_metric("rt_non_ai", "Avg_Response_Time_Non_AI_mtc"),
    g.w_metric("rt_delta", "Response_Time_Delta_Pct_mtc"),
    g.w_text("caveat", "Messaging sessions only, since the AI rollout (Jan 2025). "
             "AI-assisted = at least one AI usage record on the session.",
             bg="#FEF1EE", fg="#3E3E3C", bold=False, size="13px"),
    g.w_viz("Response_Time_Trend_Split"),
    g.w_viz("CSAT_by_Case_Type"),
    g.w_viz("Feature_Mix_by_Region"),
    g.w_viz("Feature_Hotspots"),
]
header = [("title", (0, 0, 48, 3)), ("tab_overview", (0, 3, 8, 2)), ("tab_features", (8, 3, 8, 2)),
          ("f_region", (36, 3, 12, 3))]
pages = [
    {"key": "overview", "label": "Overview", "widgets": header + [
        ("rt_ai", (0, 6, 16, 8)), ("rt_non_ai", (16, 6, 16, 8)), ("rt_delta", (32, 6, 16, 8)),
        ("caveat", (0, 14, 48, 2)),
        ("Response_Time_Trend_Split", (0, 16, 28, 14)), ("CSAT_by_Case_Type", (28, 16, 20, 14))]},
    {"key": "features", "label": "Features", "widgets": header + [
        ("Feature_Mix_by_Region", (0, 6, 24, 16)), ("Feature_Hotspots", (24, 6, 24, 16))]},
]
with open("out/dashboard.json", "w") as f:
    json.dump(g.dashboard_multi("Service Performance (AI)", "Service_Performance_AI", widgets, pages), f, indent=2)
print("wrote", len(vizzes), "visualizations and out/dashboard.json")

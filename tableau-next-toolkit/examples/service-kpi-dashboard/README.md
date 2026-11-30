# Worked example: service dashboard with a KPI triple

A generic version of an executive dashboard built for a consumer-goods service organisation in July 2026. It
shows the patterns from `runbook/design-patterns.md` on one page: a KPI triple instead of a two-bar chart, a
split trend instead of a blended one, a caveat banner, and a stacked bar next to a heatmap for the two different
"two dimensions" questions.

## The model it assumes (`Case_Service_SDM`)

| Kind | apiName | Definition |
|---|---|---|
| Data object | `Case` | One row per case; dimensions `Region`, `Case_Type`, `CreatedDate`. |
| Data object | `Messaging_Session` | One row per messaging session, ManyToOne to `Case`. |
| Data object | `AI_Usage` | One row per AI feature use, ManyToOne to `Messaging_Session`; `Feature_Name`. |
| Calculated dimension | `AI_Assisted_Session_clc` | `IF ISNULL({ FIXED [Messaging_Session].[Id] : MAX([AI_Usage].[Id]) }) THEN 'Not AI-assisted' ELSE 'AI-assisted' END` |
| Calculated dimension | `AI_Feature_Bucket_clc` | `CASE` / `CONTAINS` buckets over `[AI_Usage].[Feature_Name]`, ending in `'Other'` |
| Calculated dimension | `Session_Month_clc` | `DATETRUNC('month', [Messaging_Session].[Start_Time])` |
| Calculated measure | `Avg_Response_Time_min_clc` | `AVG(IF [Messaging_Session].[Start_Time] >= #2025-01-01# THEN [Messaging_Session].[Agent_Response_Time_sec] END) / 60` (scoped to the rollout era) |
| Calculated measures | `Avg_Response_Time_AI_clc`, `..._Non_AI_clc`, `Response_Time_Delta_Pct_clc` | Same measure restricted to each side of `AI_Assisted_Session_clc`, and `100 * (non - ai) / non` |
| Calculated measures | `AI_Sessions_clc`, `Avg_CSAT_clc` | `COUNTD([AI_Usage].[Session_Id])`; survey average |
| Metrics | `Avg_Response_Time_AI_mtc`, `Avg_Response_Time_Non_AI_mtc`, `Response_Time_Delta_Pct_mtc` | Time dimension `Messaging_Session.Start_Time`, identifying dimension `Case.Region`, delta metric with `SentimentTypeUpIsGood` and `(%)` in its label |

How to build those fields and metrics: `../../../data360-semantic-layer-toolkit/`.

## Run

```bash
cd examples/service-kpi-dashboard
python3 build_dashboard.py          # writes out/viz_*.json and out/dashboard.json
```

Then POST each visualization, open each one, and only then POST the dashboard (`runbook/dashboards-rest.md`
section 5). Check the result with `python ../../scripts/tn_rest.py -o <alias> bundle Service_Performance_AI`.

## What to notice

- The three cards on the overview are metric widgets; each label carries its unit.
- The trend has one line per side of the flag, so "did it improve over time" is visible directly.
- The flag is built on actual AI usage records, not on "has a messaging session", and every measure is scoped to
  the rollout era. The caveat banner states both.
- The features tab answers "what is the mix per region" with a stacked bar and "which region lags on which
  feature" with a heatmap.

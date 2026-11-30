# 01 — Measure usage per project and client

## 1. Export the usage

Cursor dashboard → Usage → export the CSV (`team-usage-events-<team>-<date>.csv`). Pick the widest
date range you have; the export is per user and one row per charged request.

Columns used: `Date` (UTC), `Model`, `Kind`, `Input (w/ Cache Write)`, `Input (w/o Cache Write)`,
`Cache Read`, `Output Tokens`, `Total Tokens`, `Cost`.

Several exports can be passed at once; identical rows are counted once.

## 2. Map project folders to clients

Copy `templates/usage_config.example.json` somewhere private (it names customers). In `clients`,
each entry is `[regex on the project folder name, client]`, first match wins. Folder names are the
directories under `~/.cursor/projects/` with `project_prefix` stripped, e.g.
`Users-jdoe-cursor-projects-Acme-Data360` → `Acme-Data360`.

List your folders to write the patterns:

```bash
ls ~/.cursor/projects | sed 's/^Users-<you>-cursor-projects-//'
```

`returns` is optional: the deal value per client (closed-won and open pipeline) so the report can
show spend next to return. One way to fill it for Builders: the opportunities linked to your
engagement cases, either through the case's Related Opportunity or through the
linked DSRs (`Deal_Support_Request__c.Opportunity__c`), with `convertCurrency(Amount)` for USD.

## 3. Run

```bash
python3 scripts/usage_report.py --csv ~/Downloads/team-usage-events-*.csv \
  --config ~/usage_config.json --out /tmp/ai-usage [--from 2026-10-01 --to 2026-11-30]
```

Writes `by_project.csv`, `by_client.csv`, `by_month.csv` (client × month) and `drivers.md`.
Needs Python 3; numpy is optional (used only for the cost split by token type).

## 4. Read `drivers.md`

| Section | What to look at |
|---|---|
| Cost by model | Share on thinking-high / xhigh models; see lever 5 in `02-reduce-cost.md`. |
| What the money pays for | Cache read + cache write normally dominate. Output above ~20% means the agent writes a lot (long files, big diffs). |
| Context per request by month | **Floor (p5)** = fixed overhead per request; **Median** = typical chat length; **Cost / request** = the trend to watch. |
| Cold-cache share | Requests that wrote more to the cache than they read: new chats and chats resumed after the cache expired. |
| Top 5% / >2M re-read | How much of the bill comes from a few very long agent loops. |

## 5. Track it

Re-run monthly with the same config. The three numbers to report: cost per request, median
context per request, and cost per client next to its return.

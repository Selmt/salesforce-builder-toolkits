# AI Usage Toolkit

Measure what your Cursor agent usage costs per project and per client, find out what drives the
cost, and cut it without losing output.

Built November 2026 from one Solution Engineer's full Cursor usage export (March to November 2026, 14,395 charged requests).

## What's in here

| Path | Purpose |
|---|---|
| `AGENT_INSTRUCTIONS.md` | How an AI agent runs the report and works cheaply. Paste into a project rule or read first. |
| `GOTCHAS.md` | Export quirks and the limits of the project allocation. |
| `runbook/01-measure.md` | Export the usage CSV, configure clients, run the report, read it. |
| `runbook/02-reduce-cost.md` | The levers, ranked by what the data showed, with how to apply and how to check each. |
| `scripts/usage_report.py` | Usage CSV + local agent transcripts → cost by project, client and month, plus the drivers. |
| `scripts/skill_usage.py` | Which Claude Code plugins, plugin MCP servers and personal skills were used in the last N days. |
| `templates/usage_config.example.json` | Project-folder → client mapping and optional deal values. |
| `templates/usage-coach.mdc` | Always-applied rule: the agent tells you when to start a new chat or switch model. |
| `templates/PROJECT_STATE.md` | One-page project state, so a fresh chat can continue without the old one. |
| `templates/project-AGENTS.md` | Short project instructions that make the agent read and update that state. |

## Quick start

```bash
cp templates/usage_config.example.json ~/usage_config.json   # map your project folders to clients
python3 scripts/usage_report.py --csv ~/Downloads/team-usage-events-*.csv \
  --config ~/usage_config.json --out /tmp/ai-usage
```

Keep your filled-in config outside this folder: it names customers.

## What the data showed (2026-11-17, Cursor usage export)

- **Context drives cost, not output.** Re-reading cached context was 57% of cost and writing new
  context to the cache 34%. Output tokens were 8%; fresh, uncached input was close to 0%.
- **Context per request kept growing.** The median request carried 350k tokens in May and 2M in
  November. Cost per request went from $0.89 to $3.04.
- **There is a fixed floor.** Since August even the smallest requests (5th percentile) carry
  120–160k tokens: always-applied rules, the skill list and the MCP tool catalog travel with every
  call.
- **Long agent loops dominate.** Requests that re-read more than 2M cached tokens were 72% of cost;
  the top 5% of requests were 36%.
- **Thinking-heavy models were a third of the bill.** Opus thinking-high and xhigh, plus GPT high,
  were over half of the spend.

- **Breaks are expensive in big chats (added 2026-12-23).** After a gap of 5 minutes or more, most
  requests rewrote nearly the whole context: about 30% of Opus 5.5 medium cost, 5 Oct to 15 Nov.
  See runbook 02, "Breaks".

## Conflicting guidance

- **Model switching (2026-12-23).** The usage coach used to suggest switching model in the current
  chat. Recommended now: switch with the next new chat, because a switch can rewrite the whole
  context. Switching mid-chat still applies when the current model is stuck.

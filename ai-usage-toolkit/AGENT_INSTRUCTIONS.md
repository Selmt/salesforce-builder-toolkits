# Agent instructions — AI usage

## When asked for a usage or cost report

1. Ask for the Cursor usage export CSV if none is given (dashboard → Usage → export). Don't try to
   read the dashboard with the user's session or stored app tokens.
2. Find the user's config (project folder → client map). If there is none, list
   `~/.cursor/projects`, propose the mapping and ask the user to confirm it.
3. Run `scripts/usage_report.py` (see `runbook/01-measure.md`). Don't hand-roll the allocation.
4. Present cost by client (and by project if asked), then the three trend numbers: cost per
   request, median context per request, floor context per request.
5. State the limits every time: allocation by time, unattributed share, Claude Code not included,
   returns are context rather than attribution.
6. Keep customer names and deal values out of shared toolkits and public repos.

## When asked how to reduce usage

Use `runbook/02-reduce-cost.md`. Lead with the levers the user's own `drivers.md` points to; don't
recite the whole list.

## Working cheaply yourself (always)

- Query only the fields you need and limit rows; write large results to a file and summarise.
- Read files with offset/limit when only part is needed; search before reading.
- Use subagents for broad exploration; give mechanical subagents a cheaper model.
- Don't re-read files you just wrote or re-run queries whose result you already have.
- When a task is done and the user moves to an unrelated one, suggest a fresh chat with a short
  handoff summary.

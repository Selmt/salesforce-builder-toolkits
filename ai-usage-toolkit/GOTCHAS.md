# Gotchas

- **No project in the export.** The Cursor usage CSV has no project, repo or chat id for local
  agents (`Repo`, `Cloud Agent ID` are empty). Per-project cost is an allocation by time from the
  local agent transcripts, not a measurement. Say so when you share it. (2026-11-17)
- **Transcripts only carry user-turn timestamps** (`<timestamp>... (UTC+1)</timestamp>`), with the
  UTC offset at the time. The export's `Date` is UTC. The script converts; don't compare raw
  local times with export times. (2026-11-17)
- **Parallel sessions share a request.** A request that falls inside two projects' active windows
  is split equally. Many open agent windows blur the allocation. (2026-11-17)
- **Unattributed rows** (about 6% in the first run) are requests outside any transcript window:
  deleted transcripts, empty Cursor windows, or agent runs that continued more than `--cap`
  minutes after the last user turn. Raising `--cap` lowers it but blurs attribution.
- **`Cost` is not always a number.** Some rows say `Free`; `Kind` includes `Errored, No Charge`
  and `Aborted, Not Charged`. The script counts them as $0. (2026-11-17)
- **A row is one request, not one model call.** An agent turn with many tool calls is one row, so
  `Cache Read` per row can reach millions of tokens. (2026-11-17)
- **Finding cache rewrites.** Don't look for rows where most input is uncached: a row covers many
  model calls, so one full rewrite followed by cheap cached steps still looks 90% cached. That test
  put rewrites at 6% of cost; the better one gave 34% (30% after gaps of 5 minutes or more). Compare
  cache write + fresh input with the average context per step: (all input tokens) / (steps in that
  turn, from the transcript). A ratio of 0.7 or more means most of the context was written again.
  Limits: requests are matched to messages by time, gaps run from message to message and include the
  agent's working time, and summarising or a model switch also causes rewrites. (2026-12-23)
- **Exports overlap.** Exports for different date ranges repeat rows; the script drops exact
  duplicates (date, model, total tokens, cost).
- **The dashboard tile lags.** The monthly total on the dashboard was a few dollars below the
  export taken minutes later. Use the export. (2026-11-17)
- **Claude Code is separate.** Claude Code sessions (`~/.claude/projects`) are billed elsewhere and
  not in the Cursor export. Their transcripts do contain `usage` token counts per message.
- **Returns are context, not attribution.** Program-level deals cover many engagements; showing a
  deal next to a project's spend does not mean the spend produced it.

# 02 — Reduce cost

Ranked by what the data showed (2026-11-17, one user's Cursor export, Mar–Nov 2026): re-reading
cached context was 57% of cost, writing context to the cache 34%, output 8%. Most levers below
make the context smaller, shorter-lived or less often rewritten. Check each with `usage_report.py`
a week or two later.

## 1. One task per chat; start fresh instead of continuing

Every call in a chat re-reads the whole conversation. Median context per request went from 350k
tokens (May) to 2M (November) because chats ran long and kept every tool result.

- Start a new chat when the task changes (a new customer, a new deliverable, "now do X instead").
- When a chat has done a lot, ask for a short handoff ("summarise state, files, next steps in
  10 lines"), open a new chat and paste it.
- Keep a long-running project's state in one short file so a fresh chat doesn't need the old one
  (2026-12-23, new practice, saving not measured yet):
  - Copy `templates/PROJECT_STATE.md` to the project root and fill it in: goal, orgs, status,
    decisions, next steps, constraints, links.
  - Copy `templates/project-AGENTS.md` to the root as `AGENTS.md`, or merge it into the existing
    one. It tells the agent to read the state first and keep it current.
  - Keep the state to one page and replace old lines. Everything read at the start of a chat is
    re-read on every later call, so a growing log would bring the cost back.
  - Reusable lessons go in a toolkit; project facts stay in the project's private repo.

Check: median context per request and the ">2M re-read" share fall.

### Breaks: finish before you step away

After a pause the provider's prompt cache has usually expired, and the next message writes the whole
context again at the cache-write rate (about 12 times the read rate on Opus 5.5 medium).

One user's Cursor data, 5 Oct to 15 Nov 2026 (analysed 2026-12-23), by minutes since the previous
message:

| Gap | Requests that rewrote at least 70% of their context |
|---|---|
| 2–6 min | 13% |
| 6–10 min | 59% |
| 10–60 min | 73% |
| 1–2 h | 87% |
| over 8 h | 99% |

Rewrites after gaps of 5 minutes or more were about 30% of Opus 5.5 medium cost, typically $1.60 to
$1.80 each. With smaller contexts (from 17 Nov) a rewrite was about $0.50, from a small sample.

- Finish the task or write the handoff before a break, and start the next task in a new chat.
- Send follow-ups together while the chat is active instead of one every ten minutes.
- For the same task, continuing after a short break is fine; the rewrite is the price of the context.

These are estimates; see "Finding cache rewrites" in `GOTCHAS.md`.

### Context window: 300k by default, 1M by exception

Added 2026-12-23. Capping the window at 300k was the biggest single lever in one user's data: an
estimated 48% less re-reading with the same long chats (modelled on 5 Oct to 15 Nov 2026). After the
switch, about two thirds of 145 new chats never reached a limit that made Cursor summarise.

Test: **would the task fail if the agent read the material in parts and kept notes?** If not, stay
on 300k. Rules, tools and MCP servers took about 70k of the window in this setup, so 300k leaves
roughly 200k for the work.

| Use 1M for | Stay on 300k for | Because |
|---|---|---|
| Audit or refactor where many files must be checked against each other | Multi-day builds | A new chat per deliverable plus `PROJECT_STATE.md` carries the state |
| Several long documents where exact wording matters across all of them | Comparing orgs, metadata or large exports | A script can compare them and return only the differences |
| A bug that needs code, logs and traces together, after 300k lost details to summarising | Log, chat or documentation research | A subagent returns only the summary |

When you do use 1M:

1. Start a new chat for that one task and go back to 300k afterwards.
2. Finish in one sitting. At Opus 5.5 medium rates, rewriting 900k tokens after a break costs about
   $4, against about $1.20 for 270k.
3. Save the findings to a file before you stop.

The usage coach rule carries the short version, so it applies in every project.

## 2. Keep tool output small

Whatever a tool returns stays in the context and is re-read on every later call (and is first
written to the cache, the 34%).

- Query only the fields needed; `LIMIT` SOQL/SQL; never dump full JSON describes or API
  responses into the chat. Write big results to a file and print a summary.
- Read files with offset/limit when only a section is needed; use `rg` with a file glob instead
  of reading whole trees.
- Don't re-read a file you just wrote.

Check: cache-write share of cost and cost per request fall.

## 3. Push exploration into subagents

A subagent's context is thrown away when it returns; only its summary enters the main chat. Use
one for codebase searches, "find where X is configured", log digging and Slack/GUS research.
Give mechanical subagents a cheaper model.

## 4. Lower the fixed floor

The smallest requests have carried 120–160k tokens since August. Part of that is what Cursor
sends on every call: always-applied rules, the list of available skills, and the MCP server and
tool catalog.

- **MCP servers:** disable the ones you are not using this week (Cursor Settings → MCP). Every
  enabled server adds its catalog entry; a few servers add long usage instructions. Re-enable when
  needed.
- **Plugins / skills:** run `scripts/skill_usage.py --days 120`. Disable zero-use Claude Code
  plugins (set them to `false` under `enabledPlugins` in `~/.claude/settings.json`; Cursor lists
  the skills of enabled plugins too) and move zero-use personal skills from `~/.cursor/skills` /
  `~/.claude/skills` to a `skills-archive/` folder next to them. Both are reversible. Each installed
  skill adds a line to every request; disabling a plugin also drops its MCP servers and agents.
- **Always-applied rules:** keep them short and few. Make a rule agent-requestable (description
  only) or glob-scoped if it only matters for some tasks (for example a git-backup rule or an MCP
  setup guide).

Check: the "Floor (p5)" column drops. A quick test: send the same one-line prompt in a fresh chat
before and after, and compare that request's row in the next export.

## 5. Match the model to the task

Thinking-high, xhigh and GPT-high models were over half of the spend. Default to a medium
reasoning model; switch to high or xhigh only for hard design or debugging, and back afterwards.
Use a smaller model for mechanical edits, renames and file moves.

Choose the model when you start the chat. Caches are separate per model, so the first message on
another model writes the whole context again (Claude Code docs, and a colleague's Claude Code test,
Nov 2026, n=3; not tested in Cursor). Switch inside a long chat only when the current model is stuck.

Check: "Cost by model" shifts towards medium and small models without the task count dropping.

## 6. Fewer parallel agents on the same thing

Parallel agents each carry their own full context. Run them in parallel for independent tasks;
don't open a second agent to "also look at" what the first is doing.

## 7. Let the agent coach you

Install `templates/usage-coach.mdc` as an always-applied rule in `~/.cursor/rules/`, and paste the
same text into `~/.claude/CLAUDE.md` for Claude Code (use `/clear` and `/model` there). The agent
then opens its reply with one "Usage tip:" line when it is time for a new chat or a different
model. The rule is about 2.5 KB, so it costs little on every call; keep it that short.

## What not to cut

Output tokens are under 10% of cost: asking for shorter answers saves little. Don't trade away
verification steps (read-back after deploys, dry runs) to save tokens.

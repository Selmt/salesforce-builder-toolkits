# Instructions for AI coding agents using this toolkit

Use this when you are an AI agent asked to write, fix, publish or test an Agentforce agent built with
Agent Script.

## Before writing or changing a `.agent` file

1. Read `lessons/README.md` and the lessons that match the task. They record behaviour the official
   docs don't cover or contradict.
2. Look up syntax in `agent-script-docs/agent-script/` (index: `agent-script.md`). Use the full
   examples in `agent-script-docs/agent-examples/` as templates.
3. If a lesson and the official docs disagree, follow the lesson for the case it describes (for
   example employee-agent voice) and the docs everywhere else. Mention the difference to the user.

## Checks that catch most problems

- Every action input and output from the schema is declared, and every input is bound at the call site
  (lesson 01).
- Write actions are unlocked by action outputs, not by flags the model sets (lesson 02).
- Descriptions are under 1000 characters (lesson 01).
- Prompt templates the agent uses are active: Published plus root `activeVersionIdentifier`
  (lesson 04).
- `bundle-meta.xml` has no `<target>`, and you publish with `--skip-retrieve` (lesson 05).
- After publishing: verify `BotVersion`, the compiled `GenAiPlannerBundle`, and `agentAccesses`
  (lesson 05).
- Preview with `--use-live-actions` and read the trace; never accept a figure you can't reproduce
  (lesson 06).
- Test as real users with `scripts/panel_chat_as_user.py`, never a new script. Select the agent in
  the panel, because it opens on the default assistant. Cover a leaf-territory rep, a manager and a
  user on a parent territory (lessons 06, 17).
- When a tester reports wrong behaviour, read their session in the trace DMOs first. If they used
  "Log in as", the trace is empty, so reproduce with the panel script (lesson 16).
- "My territory" = assigned territories plus all descendants, regardless of `RoleInTerritory2`, and
  the same scope as the Data 360 policies (lesson 17).
- For service agents, read back that every referenced Flow and messaging channel is active before
  publishing. Clone the queue, routing configuration, Flows, channel and Embedded Service deployment
  as one isolated route, with a teardown inventory (lesson 15).
- A subagent that must call a card action and then show it uses the flag pattern; never `run` the
  card action, because the display tool only follows a model-called action (lesson 09).
- Buttons that start the agent (AI Summary "Ask Agentforce", `accApi` `execute()`) send fixed
  utterances. Route on them exactly, with and without a full stop, and gate every other route with
  `!=` (lessons 09, 20).
- Before saying a page change is visible, check which Lightning page each tester's profile gets;
  admins often get a different page (lesson 20).
- Prompt templates: one Apex resource per class, template-built inputs with an optional caller
  override, and remove old template versions before deleting a class (lesson 21).

## Saving rounds (time and tokens)

- Before proposing names, query the org's existing classes and templates for the naming convention.
- The DX MCP `deploy_metadata` tool can reuse an earlier directory or file list. Deploy from a fresh
  `/tmp` project that holds only the files to deploy; if it still deploys stale content, fall back
  to `sf project deploy start` with the user's agreement. After a timeout, check the job with
  `sf project deploy report` before deploying again.
- Don't copy a file and edit it in parallel tool calls; the copy may pick up the old content.
- Session traces in Data 360 lag 10–15 minutes; use the local CLI preview trace for immediate checks
  and the DMOs for panel sessions (lesson 16).
- Retire deprecated models (e.g. old Gemini Flash Lite) in templates when you add a version;
  activation of the new version fails otherwise.

## Safety

- Confirm the target org with the user before any deploy, publish, activate or retrieve.
- `sf agent validate` and a zero exit code from `sf agent publish` do not prove success.
- Don't edit `agent-script-docs/`; it is the vendored official bundle, replaced by
  `update-agent-script-docs.sh`.

## Contributing back

When you learn something new and non-obvious, propose a lesson or an edit to an existing one, in the
same shape (rule, why with the exact error text, how with a placeholder snippet, month and year
found). Keep it client-neutral: no customer or project names, org ids, record ids, usernames, emails, My
Domain hosts, org aliases, `ragFeatureConfigId` values, customer object or field names, or
credentials. If it contradicts an existing lesson, add a **Conflicting guidance** section that says
which side is newer and live-tested, and when the other side still applies.

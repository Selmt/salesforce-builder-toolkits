# Data 360 BYOC (Code Extension) Toolkit

Everything an AI coding agent (Cursor / Claude Code) needs to build, deploy, run
and troubleshoot a **Data 360 Code Extension** — custom PySpark running inside
Data Cloud's own Spark compute. Centered on the **one-to-one decision-facts
pattern** that fixes the Calculated Insight "missing-zero" problem (a decision
split reads "row not found" instead of `count = 0`), plus the headless REST
provisioning path and the managed-runtime gotchas that fail on-platform but pass
every local test.

Assembled 2026-08-22 from two shipped consumer-goods engagements (an Abandoned
Browse decision-facts table and a product XML parse).

## What's in here

| File | Purpose |
|---|---|
| `SETUP.md` | Toolchain (Python 3.11, JDK 17, Docker, SDK, CLI plugin, `pipreqs`), the `scan/run/zip/deploy` workflow, and REST/MCP access (ECAs, client-credentials, hosted MCP). **Start here.** |
| `AGENT_INSTRUCTIONS.md` | The instruction block to paste into a system prompt / `AGENTS.md` / project rule — "what to tell the AI". |
| `rules/data360-byoc.mdc` | Same guidance as an auto-attaching Cursor rule. Drop into `~/.cursor/rules/` or `<project>/.cursor/rules/`. |
| `runbook/DATA360_BYOC_RUNBOOK.md` | The long-form runbook: when to use BYOC, the output contract, Spark rules, DMO-to-DMO config + key-qualifier rule, runtime constraints, the full headless REST recipe, teardown, testing, validation, rollback. |
| `runbook/DATA360_COST_AND_BILLING.md` | Credit/cost reference: the Nov-2025 rate card, the Code Extension Compute-Unit formula (+ the "total compute time > wall-clock" gotcha), CI and native-transform row meters, and a BYOC-vs-CI cost decision guide with calculators. |
| `runbook/CUSTOMER_PROFILE_TEMPLATE.md` | Blank per-engagement table (org, package, universe, sources, downstream, schedule). |
| `templates/config.dmo-to-dmo.json` | Hand-authored DMO-to-DMO `config.json` with the PK/key-qualifier shape. |
| `templates/entrypoint.py` | PySpark skeleton: embedded rules + universe left-join + zero-fill + one-row-per-PK assert. |
| `templates/decision_rules.json` | Editable client-rules file (also embedded in the entrypoint). |
| `templates/data-transform-post.json` | `POST ssot/data-transforms` body that provisions the output DMO. |
| `templates/relationship-post.json` | OneToOne relationship POST to Unified Individual. |
| `examples/ABANDONED_BROWSE_DECISION_FACTS.md` | End-to-end DMO-to-DMO decision facts (run succeeded, one row per Unified Individual). The reference case. |
| `examples/PRODUCT_XML_PARSE.md` | DLO-to-DLO heavy parse — throughput, regex-vs-xpath, DLO native-shape provisioning, "what a failing run looks like". |

## Quick start

1. Read `SETUP.md` — install Python 3.11 + JDK 17 + Docker, the `sf` plugin and
   the `salesforce-data-customcode` SDK, and confirm the org from `.sf/config.json`.
2. Copy `rules/data360-byoc.mdc` into `~/.cursor/rules/` (or paste
   `AGENT_INSTRUCTIONS.md` into your agent's system prompt). Update the runbook
   path referenced at the top of the rule.
3. Fill in `runbook/CUSTOMER_PROFILE_TEMPLATE.md` for the engagement.
4. Copy the `templates/` into `code-extensions/<package>/payload/` and replace the
   `<placeholders>`. Keep `decision_rules.json` in sync with the embedded
   `EMBEDDED_RULES` (add a drift test).
5. Follow the runbook: local tests → deploy Code Extension once → `POST
   ssot/data-transforms` (provisions the DMO) → wait `ACTIVE` → relate → run →
   validate.
6. To cost it, use `runbook/DATA360_COST_AND_BILLING.md` — Code Extension is
   billed on Compute Units (size × compute time), not rows; CIs and native
   transforms are billed on rows processed.

## The five things that will bite you

1. `spark.conf.set` on a server-controlled property (e.g. timezone) fails the
   whole job — the runtime is already UTC.
2. Bundled `files/` are not reliably staged — embed config as a constant.
3. The valid `data-transforms` POST blocks for minutes (or 500s) but commits —
   poll, don't re-POST.
4. The PK key qualifier must point at a real, throwaway field, which then becomes
   `System` — never point it at the FK you need for the relationship.
5. Updating code = full teardown (transform → DMO → Code Extension), no in-place
   update.

## Platform updates (2026-10-17 review)

Reports from the Code Extension product team and engineers, not yet reproduced with this
toolkit. Details and links are in `SETUP.md` §2–3 and the runbook.

- Official Connect API docs for creating, deploying and running Code Extensions
  now live under "Data Custom Code".
  Check them against `templates/data-transform-post.json` and runbook §8.
- Scripts can read Zero Copy sources; external callouts and streaming transforms
  are next.
- Script runs max 12 hours, Function runs max 5 minutes, Code Extension cannot
  be disabled once enabled, and running code consumes compute credits.
- The setup page is now under Data Cloud Setup → Developer Tools.
- A data kit containing a Code-Extension-backed transform fails to deploy;
  import the transform JSON directly.
- Calculated insights gained a DCSQL dialect with CTEs and subqueries, but they
  still cannot emit rows for absent keys, so the missing-zero pattern here stands.

## Conflicting guidance

Where the field-report check contradicted this toolkit, the text was corrected and the
old statement is kept here as superseded.

### 1. Promoting with data kits

- **Current (2026-09-03):** deploying a data kit that contains a transform
  which depends on a Code Extension fails. Deploy the Code Extension, then import
  the transform JSON directly with `POST ssot/data-transforms`.
- **Superseded:** "Promote tested packages with Data Kits" (runbook §10) and
  "Promote to prod with Data Kits, never direct" (rule and agent instructions),
  stated without that exception. "Never deploy directly to production" still
  holds.

### 2. Where the Code Extension settings live

- **Current (2026-07-13):** the setup page is under Data Cloud Setup →
  Developer Tools.
- **Superseded:** "changeable later from the Custom Code tab" (`SETUP.md` §1).

### 3. Hosted MCP registration

- **Current (2026-12-22):** [register the agent in Headless Toolkit](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/setup-overview.html).
  Use the generated client ID and the server URL from Setup. See [SETUP.md §3](SETUP.md#3-rest--mcp-access).
- **Superseded:** manually create a `Data_360_MCP` ECA with the MCP scope and register
  three callbacks. This change does not replace the REST client-credentials flow for CI.


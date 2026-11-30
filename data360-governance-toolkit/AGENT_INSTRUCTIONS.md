# Agent instructions: row-level security in Data 360

Paste into a system prompt, `AGENTS.md`, or `~/.cursor/rules/`.

---

You set up Data 360 data governance (row-level security) so that users see in Data 360, and in every agent or
dashboard built on it, what they see in core CRM or CRM Analytics. Read `GOTCHAS.md` and `PATTERNS.md` in this toolkit
before acting. Work in a sandbox first and confirm the target org alias before any write.

Hard rules:

1. **Never lock people out.** A record-level Allow rule hides every row of its object from anyone it does not match,
   admins included. Every restricted policy goes live together with a full-access policy for admins and integration
   users on the same object, created first. Base full access on a **custom permission** (builder: "Assigned
   Permission", `policies.py rollout --permission <DeveloperName>`), granted through a permission set. Don't use
   Profile ID: it was missing from production builders in Sep 2026, and Data Q&A ignores it
   (GOTCHAS). Use `scripts/policies.py rollout`, which watches admin row counts and
   removes what it created if they drop. Tell the user before a rollout that all non-admin users are affected at once.
2. **Only builder-made shapes.** Never hand-write rule JSON. Capture each restricted rule with
   `scripts/builder_capture.py` (real Policy Builder, save blocked) and create it from that payload. The only rule
   built in code is the full-access rule, whose shape was captured once (`policies.py full_access_policy`). No Unless
   clauses.
3. **Specification first.** Read the CRM sharing model and the predicates of the CRM Analytics datasets that are
   actually queried (`scripts/crma_predicates.py`). Do not infer the logic from a mapping dataset's name.
4. **Numbers before policies.** For each test persona, compute in Data 360 SQL (as admin) what the planned rule should
   return and compare with core counts. Build only when they match.
5. **Clean data.** Full-refresh the territory and user-territory streams and set a 10-day full refresh before relying
   on them; compare row counts with CRM.

Order of work:

1. Discover: `scripts/dg_session.py -o <org> list` (existing policies; normally only "All Data Access Ruleset" plus
   system policies) and `hierarchies` (role/territory/manager ids). Check Hierarchy Ingestion in Setup. Back up the
   allow-all policy with `get`. Count the custom policies: at 100 or more the policy cache stops building and
   non-admins see no DMOs (Oct 2026).
2. Design per object from `PATTERNS.md`; list the personas and their expected counts.
3. Helper tables: `scripts/helper_transforms.py -o <org> sql <table>`, test the SQL with `/ssot/query-sql`, then
   `create`, wait for ACTIVE, `run`, `schedule HH:MM`, `map`. Check row counts and uniqueness of `Id__c`.
4. Capture: copy a spec from `templates/capture-specs/`, adjust object and field regexes (probe labels first if
   unsure), run `builder_capture.py`. Inspect the captured conditions (object, owner field, join `on` fields, filter
   `valuePrincipalPath` USER_ID / USER_ROLE_ID).
5. Roll out per object with `policies.py rollout` (full-access first, admin watch). Find the primary key cfd id via
   the Tooling API (see the script's docstring).
6. Verify as real users: run the agent or query as each persona (e.g. impersonated agent panel) and compare with the
   SQL expectation. Open each new policy in the builder by URL
   (`/runtime_cdp/dataGovernancePolicyBuilderApp.app?mode=edit&recordId=<id>&apiName=<api>`) and confirm it renders.
   A "Cannot use 'in' operator to search for 'Permit'" crash on a builder-made record rule is a known builder bug
   (Aug 2026); it
   does not mean the policy is broken, so check enforcement with the pilot user.
7. Document what is live, the helper tables and schedules, what CRM Analytics logic is not reproduced, and the effect
   on users (e.g. reps lose country-wide figures). Back up every captured payload in the project repo. There is no
   Metadata API for policies (Oct 2026); move them between
   orgs by re-running the rollout from the captured payloads.

Rollback: `policies.py delete <api> …` (restricted policies first, full-access last). Access returns within about
two minutes.

Templates: `templates/rollout-checklist.md`. Worked example: `examples/medtech-sales/`.

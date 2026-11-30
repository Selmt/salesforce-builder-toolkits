# Contributing

Contributions are welcome — especially updated findings, new gotchas, and fixes when Salesforce
platform behavior changes.

## Rules for every contribution

1. **Client-neutral only.** Never include customer names, customer domains, real Salesforce Org IDs
   (`00D...`), User/Record IDs, credentials, API keys, or local machine paths (`/Users/...`). Use
   placeholders (`<ORG_ID>`, `<DOMAIN>`, `user@example.com`, `Acme`).
2. **Date every finding.** Include the month/year (e.g., `(Nov 2026)`) and, where relevant, the
   Salesforce API version tested.
3. **Resolve conflicting guidance in place.** When a newer release supersedes an older workaround,
   update the recommended path and move the previous statement into the file's **Conflicting
   guidance** section rather than silently deleting context.
4. **Do not vendor copyrighted docs or binary zips.** Keep official documentation out of git and
   use refresh scripts + official links instead. Publish archives via GitHub Releases, not `dist/`.
5. **Check before opening a PR.** Search your change for secrets, org or record IDs, internal
   URLs and customer names, and make sure any script you touched still runs.

## Toolkit structure

Each toolkit folder should be self-contained:

- `README.md` — scope, contents table, and quick start
- `AGENT_INSTRUCTIONS.md` — concise instructions for AI coding agents
- `GOTCHAS.md` — symptom → cause → fix table with dated entries
- `runbook/` or `lessons/` — step-by-step procedures
- `templates/` and `scripts/` — reusable artifacts with placeholders only

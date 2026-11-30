# Salesforce Personalization Toolkit

Reusable playbook for standing up **Salesforce Personalization on Data 360** for a website: the
Website connector (Web SDK sitemap + schema), the data streams and DMO mappings it creates,
identity / party identification for identity resolution, and an end-to-end validation loop
with a real browser. Distilled from a healthcare-professional (HCP) portal build (Oct 2026); everything here is
written so it can be reused on the next site.

## Contents

| Path | What it is |
|---|---|
| `AGENT_INSTRUCTIONS.md` | Rules to paste into an agent prompt / `AGENTS.md` / Cursor rule. The short list of things that break if you get them wrong. |
| `runbook/00-product-map.md` | The product beyond the website: real-time identity and data graphs, recommenders, engagement signals, content schemas, points, decisions, experiments, calculated affinity, and the mobile, agent, email, batch and server-side channels. From the product team's master deck. |
| `runbook/01-solution-design.md` | Event model, schema design, naming conventions, identity + party identification design, what to decide with the customer before writing code. |
| `runbook/02-build-and-deploy.md` | Exact REST calls: auth, sitemap GET/PUT, schema upload, stream create, DMO mappings, teardown/recreate of a broken stream. |
| `runbook/03-validation.md` | Playwright-driven validation (register, login, browse, click), decoding the SDK's beacon traffic, and confirming rows in DLO/DMO with SQL. |
| `runbook/05-popup-campaign.md` | Pop-up/banner campaign fully by API (content schema, point, transformer, experience config), the first-visit consent fix, verification. |
| `runbook/04-gotchas.md` | Every trap we hit, with the symptom and the fix. Read before touching a live org. |
| `templates/sitemap.template.js` | Sitemap skeleton with the helpers that proved necessary (consent, data-layer readers, `clean()`, identity, party identification, action events). |
| `templates/schema.template.json` | Connector schema skeleton (identity, partyIdentification, websiteEngagement, content engagement, consentLog). |
| `templates/playwright_capture.py` | Browser harness that logs every SDK event the page sends, with basic auth, cookie banner and storage-state handling. |
| `examples/hcp-portal-web-sdk.md` | Worked example: the HCP portal sitemap page types, final event inventory, audit findings and the fixes applied. |

## Quick start (new project)

0. **Scope** — use `runbook/00-product-map.md` to agree which blocks and channels are in (manual
   content only, or recommendations with item data graphs and engagement signals).
1. **Design** — walk through `runbook/01-solution-design.md` with the customer; fill in the page-type
   and event inventory table before coding.
2. **Inspect the site** — run `templates/playwright_capture.py` with a dump of `window.dataLayer`
   and the real DOM selectors on every page type, logged out *and* logged in (gated content
   renders different markup).
3. **Schema first** — build the schema from `templates/schema.template.json`; upload in the
   Website connector UI. Every field the sitemap sends must exist in the schema or it is dropped.
4. **Sitemap** — start from `templates/sitemap.template.js`, deploy with the sitemap PUT
   (`runbook/02`), confirm the CDN beacon carries the change.
5. **Map** — connector creates the streams; map engagement and profile DLOs to DMOs
   (`runbook/02`). Never PATCH a web stream to add fields (see gotchas).
6. **Validate** — `runbook/03`: real browser traffic only, then SQL on the DLO and DMOs.
7. **Snapshot + commit** the sitemap and schema JSON after each change.

## Sources

- Builds: a healthcare-professional portal (Oct 2026), runbooks `01`–`05`.
- Product concepts:,
  Salesforce product material, summarised in `runbook/00-product-map.md`.


# Agent instructions — Salesforce Personalization / Data 360 Website connector

Paste into an agent prompt, `AGENTS.md`, or a Cursor rule.

## Before changing anything

- For anything beyond the website (recommenders, item data graphs, engagement signals, experiments,
  mobile, agent, email, batch or server-side decisions), read `runbook/00-product-map.md` first.

- Confirm the target org from `.sf/config.json` and state it before any deploy / PUT.
- Snapshot the live sitemap (`GET .../connections/{id}/sitemap`, HTML-unescape it) and the
  schema before editing. Commit snapshots alongside the change.
- Back up stream definitions and DMO mappings (JSON) before any destructive stream operation.

## Hard rules

1. **Schema is the contract.** The connector ingests only fields declared in the schema for that
   `eventType`. Unknown event types and unknown fields are silently dropped (the endpoint still
   returns 204). Add the field to the schema before sending it.
2. **Never PATCH a web (StreamingApp) data stream to add fields or mappings.** PATCH ignores
   `sourceFields` and turns mappings into *formula fields*, which then cannot be overwritten or
   removed and break the UI ("duplicate field names"). New fields go in through the schema.
3. **Schema upload is done in the UI** (Website connector → Schema → upload JSON). The API schema
   PUT is unreliable; ask the user to upload.
4. **Only real SDK traffic counts as validation.** Hand-built POSTs to `/web/events/` return 204
   and are dropped. Drive the real site with Playwright.
5. **Every `isMatch` must settle.** A page type whose `isMatch` returns a promise that never
   resolves (e.g. bare `DisplayUtils.pageElementLoaded`) blocks every later page type and the
   default. Wrap with a timeout and a cheap URL gate.
6. **Inspect the DOM logged in.** Gated content renders different markup; selectors written
   against the logged-out page will be dead.
7. **Name interactions for humans.** `interactionName` becomes the engagement action in the DMO
   (`EngagementChannelAction__c` / `ssot__Name__c`). Use `"<Page> Page Visit"` for page views and
   verb phrases for actions (`"Video Played"`, `"Material Downloaded"`). Never reuse the event
   type as the name.
8. **Actions ride on the content event type.** Send content actions (play, download, outbound
   click) as the same event type as the content view (e.g. `articleEngagement`) so they land in
   the same DMO with the content attributes. Only page-type interactions carry `pageView=1`;
   `sendEvent` actions do not, so views and actions stay separable.
9. **Clean values in the sitemap.** Decode HTML entities, collapse whitespace, trim, and null
   out GTM placeholders ("… not set"). No transforms downstream.
10. **Identity only after success.** Send `identity` on confirmed registration/login (success
    screen or data-layer user id), not on form submit.
11. **Party identification is what identity resolution matches on.** Send the platform user id
    (e.g. Gigya UID = MC subscriber key) as `partyIdentification` with the exact `IDName` /
    `IDType` the match rule uses.

## Teardown order (broken web stream)

DMO mappings → stream delete with `?shouldDeleteDataLakeObject=true` → recreate via POST
`/ssot/data-streams` (StreamingApp body) → recreate mappings. If a mapping delete is refused
because an identity-resolution field depends on it, temporarily map that DMO field from another
stream (bridge), delete, then remove the bridge. Details in `runbook/02-build-and-deploy.md`.

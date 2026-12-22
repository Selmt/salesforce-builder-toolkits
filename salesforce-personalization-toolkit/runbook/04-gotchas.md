# 04 — Gotchas (symptom → cause → fix)

| Symptom | Cause | Fix |
|---|---|---|
| UI: "There are duplicate field names in the data stream" after adding fields | Data stream PATCH on a web stream created bare-name *formula* fields; they cannot be patched over or removed | Teardown/recreate the stream (`runbook/02`). Add fields via the schema only. |
| Event POST returns 204 but nothing in the DLO | Hand-built event, or `eventType`/field not in the schema | Use real SDK traffic; add the type/field to the schema first. |
| Media/download/link events never appear | Listener selectors written for markup that doesn't exist (logged-in DOM differs), and/or custom event types not in schema | Inspect logged-in DOM; send actions as the content event type with a distinct `interactionName`. |
| Unmatched pages send no page view | An earlier page type's `isMatch` returns a never-settling promise (`pageElementLoaded` with no timeout) | Gate by URL and wrap in a timeout promise that resolves `false`. |
| Login identity missing on first load | Identity call ran before the data layer was populated | Call after `initSitemap` inside the data-layer-ready promise. |
| Registration identity sent for rejected submissions | Sent on submit | Capture on submit, send on success screen (`pageElementLoaded(successSelector)`). |
| Mapping delete: 412 "referenced in other features" / 500 naming `ssot__FormattedE164PhoneNumber__c` | Identity resolution depends on a DMO field whose last source is that mapping | Bridge: map the field from another stream, delete, recreate, remove bridge. |
| `DELETE /ssot/data-streams/{name}` fails | Missing `shouldDeleteDataLakeObject` | Add `?shouldDeleteDataLakeObject=true`. |
| Beacon still runs the old sitemap | CDN cache | Cache-buster query string; poll until a unique string appears. |
| Values like `Cow&#39;s`, `&amp;nbsp;`, trailing spaces | Data layer carries HTML-encoded CMS strings | `clean()` in the sitemap (textarea decode + whitespace collapse + trim). |
| Taxonomy fields read "brand not set" | GTM placeholder | `clean()` nulls `/ not set$/`. |
| Category name null | CMS page has empty `<h1>` and `<title>` | Fallback chain ending in the URL slug; tell the customer to fill the CMS title. |
| `pageType` "Page" vs "page" | Inconsistent fallbacks | Lower-case enums. |
| Query returns "unknown column interactionName__c" | Engagement DLO prefixes per-type fields | Use `<eventType>_<field>__c`. |
| 503 "no healthy upstream" from query | Transient | Retry; never treat as empty. |
| Login form broken in Playwright | Reused logged-in storage state | Delete the state file before login tests. |
| Gigya checkbox clicks ignored | Input hidden behind styled label | Click `label[for=<id>]` at a small offset. |
| Pop-up never shows on a first visit; "Consent opt-in is required to fetch personalization" | Sitemap starts before the cookie banner is accepted; re-running `initSitemap` doesn't re-trigger personalization | Opt-in re-run with `OnShutDown` + `OnInitSitemap` dispatch (`runbook/05`). |
| Opt-in check never true | `getConsents()` returns `{consent: {status}}` and updates asynchronously | Read `(c.consent \|\| c).status`; check after a short timeout. |
| Point create 400 "Setting criteria is not allowed for non-UI tier requests" | Targeting criteria are UI-only | Create decisions without criteria; add rules in the UI. |
| Gack "data value too large ... (max length=40)" on transformer / experience create | `description` limited to 40 chars | Keep descriptions short. |
| Experience create 400 "Unrecognized field substitutions" | Field name differs from docs | Omit; template defaults apply. |
| Sitemap/experience change not visible on the site | Beacon CDN `max-age=120` | Wait 2 minutes before browser tests. |
| Shell env (token, instance) lost between calls | Each agent shell call may start clean | Source a helper script at the start of every call. |
| GA4 Web SDK connector ingests nothing or skips site events (2026-12-22) | Site loads GTM only for ad tags (Floodlight / Google Ads) or stores events in a non-GA4 data layer (e.g. Adobe `eVars`); GA4 connector only maps fixed GA4 `window.dataLayer` event names | Verify `/g/collect` and GA4 `window.dataLayer` pushes with consent accepted; otherwise use the standard Website connector. |
| Beacon blocked on a subdomain app (booking, configurator, checkout) (2026-12-22) | Subdomain CSP `script-src` / `connect-src` blocks `cdn.c360a.salesforce.com` or the tenant endpoint | Check CSP on every subdomain host, not just `www`. Nonce is supported; `unsafe-eval` is still required by the SDK (or use server-side API). |
| SPA choice events carry the previous selection's values (2026-12-22) | Watcher/listener reads the data layer before the SPA finishes updating it | Delay choice reads (~600 ms) and treat the summary/completion step as the authoritative snapshot. |
| Duplicate personalization block after browser Back (2026-12-22) | bfcache restores a page with an "Add Before an Element" placement | Guard against duplicate injection or avoid "Add Before an Element" where bfcache applies. |
| MC Next embed code drops custom web events (2026-12-22) | Events without `websitePublicationId` are dropped | Include `websitePublicationId` when using the MC Next embed path. |

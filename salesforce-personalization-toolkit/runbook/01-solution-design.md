# 01 — Solution design

Decide these with the customer before writing a sitemap. Fill the tables in the project repo.

## 1. Page-type inventory

Crawl the site (logged out and logged in) and list every template, not every URL.

| Page type | Match rule (prefer data layer over URL) | Page-view interaction name | Event type | Actions on the page | Content zones |
|---|---|---|---|---|---|
| Home | `pathname === "/"` | Home Page Visit | websiteEngagement | — | hero, popup |
| Category / listing | listing component present (with timeout) | Category Page Visit | categoryEngagement | — | — |
| Article / content detail | `dataLayer.pageType === "<detail type>"` | Article Page Visit | articleEngagement | Video Played, Podcast Played, Material Downloaded, External Link Clicked | recommendations |
| Login / Registration | URL | Login Page Visit / Registration Page Visit | websiteEngagement | Login Initiated, HCP Login Successful, Registration Success | — |
| Forms (contact, sample) | URL | `<Form> Page Visit` | websiteEngagement | `<Form> Submitted` | — |
| **Default** (everything else) | — | Page Visit | websiteEngagement | — | — |

Rules of thumb:
- Always give `pageTypeDefault` an interaction so unmatched pages still produce page views.
- Prefer data-layer signals (`pageType`, content ids) over URL regexes; URL structures drift.
- Order matters: the SDK takes the first matching type. Put cheap, specific matches first.

## 2. Event model

| Event type | Category | Purpose | Key fields |
|---|---|---|---|
| `identity` | Profile | name, email, phone, profession/specialty, interests | `isAnonymous`, contact fields, custom profile attributes |
| `partyIdentification` | Profile | external ids for identity resolution | `IDName`, `IDType`, `userId` |
| `consentLog` | Engagement | consent state from CMP | provided by SDK |
| `websiteEngagement` | Engagement | generic page views + site actions | `pageName`, `pageType` |
| `<content>Engagement` | Engagement | content views + actions with content attributes | content id/name/type/category, taxonomy |

Design decisions:
- **One content event type per content model** (article, product, category). Actions on that
  content reuse the same type; the `interactionName` distinguishes them. This avoids new schema
  objects, streams and mappings per action.
- **Taxonomy fields** (business area/category/segment, brand, specialty, content format) go on
  every content event; they drive affinity and recommendations later.
- Check what the data layer actually holds — field names lie (on the HCP portal, `articleMedicalSpecialty`
  carried the content *format*). Document the real meaning.

## 3. Identity design

- Where does the user id live once logged in? (data layer, cookie, CDP id). Read it from there
  on every page; send identity once per session per id (sessionStorage guard) and again right
  after login to attach the email.
- Registration: capture form values on submit, send only when the success state appears.
- Party identification: pick the id that already exists in another source (e.g. Marketing Cloud
  subscriber key). Use the same `IDName` / `IDType` strings as the identity-resolution match rule
  (party identification exact match on `IdentificationNumber` + name + type).
- Confirm the identity-resolution ruleset includes that party identification rule and a
  normalized email rule.

## 4. Data quality guardrails (in the sitemap)

- `clean()` every string: decode entities, collapse whitespace, trim, null placeholders.
- Name fallbacks: data layer → `<h1>` → `<title>` minus site suffix → URL slug.
- Normalise case for enums (`pageType` lower-case).
- Decide whether to ignore developer/local hosts (e.g. `*.lndo.site`) sharing the beacon.
- Keep `setLoggingLevel("DEBUG")` and `console.log` only during build; remove before go-live.

## 5. Downstream checklist

- Engagement DLO → DMO mappings: `interactionName` → action field, `pageView` → page-view flag,
  `eventType` → engagement type, content and taxonomy fields → custom DMO fields.
- Real-time data graph: include every engagement DMO you plan to personalise on (the HCP portal
  build initially left WebsiteEngagement out).
- Identity resolution: verify that a test user's web profile merges with the CRM/MC profile.
  It only runs in real time when the ruleset's Unified Individual is the root of the real-time profile
  data graph, and fuzzy rules act as exact there (`00-product-map.md`).
- Recommendations: one item data graph per recommendable item type, with every field the content
  schema should return; engagement signals and metrics for objective recommenders, experiments and
  attribution (`00-product-map.md`).

## 6. Connector choice and dynamic-site patterns (2026-12-22)

- **Standard Website connector vs GA4 Web SDK connector:**
  - The GA4 connector subscribes to `window.dataLayer` and only maps a fixed set of GA4 recommended
    and auto-collected event names (`page_view`, `view_item`, `select_item`, `add_to_cart`,
    `generate_lead`, `search`, etc.). It does not read non-GA4 data layers (such as Adobe `eVars`).
  - Before choosing it, verify in browser DevTools (after accepting consent) that the site actually
    fires GA4 (`G-` / `/g/collect`) and pushes GA4-shaped events to `window.dataLayer`. Many sites
    load GTM only for ad tags (Floodlight / Google Ads) while running Adobe Analytics.
  - The GA4 connector treats objects generically rather than matching a custom personalization data
    model (multi-step configurators, custom product attributes, comparisons), and still requires
    deploying `c360a.min.js` plus sitemap-level consent and `partyIdentification`.
  - Use the **standard Website connector** whenever the site has a non-GA4 data layer or needs a
    tailored personalization schema.
- **SPAs and dynamic sites:**
  - Prefer a stable data layer over CSS selectors, and freeze page-type names before building
    personalization experiences.
  - On SPA flows where URL and data layer change without a full reload, trigger
    `SalesforceInteractions.reinit()` on route change or watch a composite data-layer signature.
    Avoid fragile DOM selector replacement inside React apps; prefer CMS content zones on
    server-rendered pages or data-driven decisions.
- **Headless CMS and inventory APIs:** the Web SDK captures visitor behaviour, not content or
  catalog metadata. Ingest CMS/catalog records via a Data 360 connector or feed.

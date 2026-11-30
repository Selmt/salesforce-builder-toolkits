# Agent instructions — MC Next on Data 360

Paste into an agent prompt, `AGENTS.md`, or a Cursor rule.

## Safety
- Before any deploy, publish or send, read the project's `.sf/config.json`, state the target org, and pass `-o <alias>`
  explicitly. Never guess an alias.
- Test sends go to **one controlled address**. Before activating a send Flow:
  1. segment `publishSchedule` is `NoRefresh` / `NO_REFRESH`;
  2. publish once with **no active Flow** on that segment root and check the activation audience row
     (`AAL_<target>__dlm`, `Activation_Record__c.EmailAddress`) is the test address;
  3. the Flow has a guard decision on the exact test key;
  4. sandbox email allow-lists match domains only, so other recipients on the same domain are not protected.
- **Deactivate every send Flow right after its one send**, with Tooling
  `PATCH tooling/sobjects/FlowDefinition/<300 id>` body `{"Metadata":{"activeVersionNumber":null}}`. Deploying the Flow as
  Draft does **not** deactivate it. Confirm with `FlowDefinitionView.IsActive = false`.
- Snapshot CMS content and Flow XML before changing them; commit after each test.

## Identity contract (what decides personalisation)
- The **activated object** determines the activation row key, which contact point is chosen (one per activated record),
  and the id MC Next writes to `ssot__EmailEngagement__dlm.ssot__IndividualId__c` and to the click token `sftoken.individualId`:
  - Individual → source Individual Id; Unified Individual → source Individual Id via the contact-point path;
  - Unified Account → Unified Account Id; custom DMO → its primary key.
- A Data Graph only resolves when its **root key equals that id**. Ids carried as ordinary activation attributes are
  not used for graph lookup.
- The activation-triggered Flow's start object must be the **segment root**, not the activated object (until the
  announced fix).

## Personalisation sources, in order of reliability
1. Activation attributes (Triggering Activation Data), referenced by their **preferred names**.
2. A Start-element Data Graph whose root = activated key (allow time for graph data; field advice is ~30 min Wait).
3. Landing pages: the Data Graph bound to the page, resolved from the click token.
4. Explicit `cdpGetDataGraph` / `cdpGetDataGraphByLookup` actions return JSON text — use for decisions only.

## CMS content by API
- GET returns `text` / `rawHtml` HTML-escaped. **Unescape before writing**, or markup is stored escaped twice and renders as text.
- Strip or replace org-local references when copying across orgs: brand (`lightning:brandSource.contentKey`), images,
  background images, favicon, reusable content blocks, record data providers with record type ids.
- Expressions: one `sfdc_cms__multiLevelExpression` per field in `lightning:expressions`; reference as
  `{!$Expression.<Key>}` in heading/paragraph text, or `{{fallback (get (get @root "$dataGraph") "<field>") ""}}` in HTML blocks.
- Update content with `PUT /connect/cms/contents/variants/{variantId}` (body `{title, contentBody}` only); publish with
  `POST /connect/cms/contents/publish`; poll status — a publish can return success while the item is still Draft.
- For emails that stay drag-and-drop editable, build sections/columns/native blocks, not one `lightning/html` block;
  folders can't be created by API yet. See `runbook/08-email-content-by-api.md` (2026-10-31).
- **Module libraries:** `emailFragment` blocks are linked-only (no per-email override). Put campaign copy in a
  **template** native section + Controlled Editing (UI locks; not on reusable blocks). Do not expect Agentic Content
  to assemble from a customer emailFragment library — it freestyles from brief + brand; MCB / Octopus ≠ that library.
  Outlook: no VML on native components; use HTML-module fallbacks + `render_check.py`.
- Check client rendering with `scripts/render_check.py` (builder preview → parts under Gmail's clip limit → test
  sends to the config's own addresses → the HTML Gmail and Outlook.com kept → verdict table). Read its summary, open
  only the flagged screenshots. Never judge backgrounds from Gmail's print view: it drops them all (2026-11-17).

## Consent (Help 005316463 and 005389883, checked 2026-10-31)
- MC Next consent is keyed on the **contact point value** (email, phone, device id) + **Communication Subscription
  Channel Type** id, agnostic of PartyId / Individual. **Where it is stored depends on the tenant (checked
  2026-11-17):** tenants set up on 264+ after the HSDB gate keep it in the org's HSDB (`MessagingSubscriptionConsent`,
  sub-second, no cache) and sync a copy to the **Communication Subscription Consent** DMO; older tenants keep it in
  Data 360 DLOs behind a cache (90 days). Either way the DMO is what segments
  and Flows read, and only supported writes reach the store that sends obey. Check the org perm
  `ConsentOnHsdbProvisioned` to tell which.
- Create Consent only accepts channel types MC Next created (its own Email `EngagementChannelType`); subscriptions made
  in CRM beforehand may be reusable, channel types are not (consent product team, Salesforce support, 2026-11-02).
- Supported writes only: bulk CSV import (≤ 50,000 rows per file), Consent Status component, unsubscribe links,
  preference pages, SMS/WhatsApp opt-outs, **Create Consent / Consent Request** in Automation Event-Triggered,
  On-Demand or Data Cloud-Triggered Flows.
- **Unsupported** (consent may be ignored or wrongly applied at send time): a data stream mapped directly to the consent
  DLO, Ingestion API into the consent DMO, a Batch Data Transform writing a DLO mapped to CSC, the legacy
  `MessagingConsent` / `MessagingConsentV2` flow actions.
- Migrating CRM consent (`CommSubscriptionConsent`, legacy `ContactPointTypeConsent`): stream it unmapped as staging,
  stage rows with a Batch Data Transform, then a Data Cloud-Triggered Flow calls Create Consent. Small POCs: CSV import.
- Enforcement is at send time through the Communication Subscription chosen on the send action. Segmenting directly on
  consent isn't supported; use a Calculated Insight on consent as a segment filter (metered).
- Never delete an active or historical Communication Subscription: it deletes its consent history.
- Source: [How consent is stored and written](https://help.salesforce.com/s/articleView?id=005316463&language=en_US&type=1),
  [Segmentation and the consent model](https://help.salesforce.com/s/articleView?id=005389883&language=en_US&type=1),
  [Trailhead consent data model](https://trailhead.salesforce.com/content/learn/modules/consent-management-with-salesforce/design-the-consent-data-model-for-general-consent).

## B2B Analytics for Marketers (2026-11-01)
- Its "deploy Sales data kit / Events data kit" prerequisites are a **field-mapping check**, not a kit check. In an org
  with its own CRM streams, never deploy the Sales data kit (locked mappings, Support unlock); map the required fields.
- Check with `POST .../marketing-intelligence/default/modeling/validate-dmo-fields` using names **without** `ssot__`
  (prefixed names always answer `false`). Fields mapped only from `MarketingIntelligence*__dll` placeholders don't count.
- Categories: Opportunity **Other**, User **Profile**, Event **Engagement** on `CreatedDate`. Check each DMO's category
  first. Field lists and mapping pairs: `runbook/09-b2b-analytics-prerequisites.md`.

## Forms
- No Data Graph pre-fill or merge pills in forms yet; programmatic `{!$Expression.*}` in form
  paragraphs renders.
- A form accepts one Flow. Publishing the form activates it. Form-Triggered Flows cannot be updated by Metadata deploy;
  create new versions with Tooling `POST /services/data/v68.0/tooling/sobjects/Flow` (`FullName` `<ApiName>-<n>`).
  `scripts/flow_version.py` converts the repository `.flow-meta.xml`, diffs it against the latest version and posts
  the next one (`--post`); `scripts/form_test.py` submits the live form and prints the records the Flow made (2026-11-17).
- Submissions are not stored anywhere unless the Flow saves them. Read answers with `{!$Form.<field name>}`; `$Record` is invalid.
- Sending an email from a Form-Triggered Flow needs a first element that creates a Contact/Lead/Prospect or a Subflow
  returning `recordId`.

## Personalisation syntax

Before writing any merge field, link or form pre-fill, read `runbook/07-personalization-howto.md`. Use the email's registered data source key, take the first item of related lists, encode activation field names with special characters (`_32` space, `_95` underscore), wrap link values in `encodeURIComponent`, and test with a guarded Flow send, not preview.

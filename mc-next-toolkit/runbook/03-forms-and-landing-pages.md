# 03 — Forms and landing pages by API

## CMS basics
- Read: `GET /connect/cms/contents/<contentKey>` (returns `managedContentId`, `managedContentVariantId`, `status`, `contentBody`).
- Create: `POST /connect/cms/contents` `{contentSpaceOrFolderId, contentType, title, urlName, contentBody}`
  (`sfdc_cms__form`, `sfdc_cms__landingPage`, `sfdc_cms__email`).
- Update: `PUT /connect/cms/contents/variants/<variantId>` `{title, urlName, contentBody}` (PUT/PATCH on the key → 405).
- Publish: `POST /connect/cms/contents/publish` `{description, contentIds:[...]}`; poll status; a second publish while one
  runs is refused (`another publish action is in process`).
- Public landing page URL: `https://<site>/lp/landing-page/<urlName>-<contentKey>` (the key alone or urlName alone →
  Invalid Page). Allow a minute of site cache after publishing.

## Copying content between orgs
1. GET source; deep-copy `contentBody`.
2. `html.unescape` every `text` and `rawHtml` attribute (GET returns them escaped once; writing that back double-escapes).
3. Replace or drop org-local references: `lightning:brandSource` (take the target org's), `favIcon`, `lightning/image`
   blocks, `lightning:backgroundImage.image`, `sfdc_cms/reusableContentBlock`, record data providers with record type ids.
4. Set the target data provider (`sfdc_cms__dataGraphDataProvider` with `dataGraphApiName`, `dataspace`) and expressions.
5. For a landing page embedding a form, set `lightning/form.attributes.formInfo` to the new form key.
6. Create as Draft; add the Form Flow; publish form, then page.

## Form ↔ Flow lifecycle (gap F5)
- One Flow per form (`The form you selected is already associated with a flow`).
- Recommended order: create form → create its Flow as Draft from the form → publish form (activates the Flow) →
  embed in landing page → publish page.
- `has been edited, so it needs a new flow version`: deactivate the active version, open and save to get a Draft, publish
  the form, then the page.
- Headless: Metadata deploy creates a new Form-Triggered Flow but cannot update it (`unexpected error … (391507478)`).
  New versions: `POST /services/data/v68.0/tooling/sobjects/Flow` with `{"FullName":"<ApiName>-<n>","Metadata":{…}}`
  (`templates/form_flow_tooling_version.json`). The version is activated on create.

## Saving submissions (gap F2)
- Without a save target, a submission only fires `MngContentFormActionEvent` (`FormContentKey`, `FormData`, `IndividualKey`,
  `FormVersion`), which is not stored.
- In the Form-Triggered Flow, read answers as `{!$Form.<formInputNameProperty>}`; `$Record` is invalid.
- Typical saves: Task on the Account, custom "sign-up" record, Lead. Check picklist values (`Priority`, `Status`) exist in the
  target org — invalid values only fail at run time.
- Identify the submitter with a hidden field (Individual/Contact Id) or the submitted email, then look up the Contact
  (gap F3). A lookup filtered only on `Id is not null` returns an arbitrary record.

## Sending an email from a Form-Triggered Flow (gap F4)
The first element must create a Contact/Lead/Prospect, or be a Subflow with an output variable `recordId`
(`templates/subflow_find_contact.flow`). Data Graph merge fields in that email need a 24 h Wait before the send.
Activate the subflow before the parent and check debug runs use the latest subflow version.

## Enable landing-page tracking (page views, form submits, link and button clicks → `ssot__WebsiteEngagement__dlm`)
Source: Help "Track Activity on Marketing Landing Pages" (`mktg.mktg_tracking_landing_pages_parent`), and an internal enablement guide.
All steps are on the hidden Experience Cloud site **Marketing Landing Pages** (Setup → All Sites → Builder); don't add
content to that site.

With a consent banner (recommended where consent is required):
1. Create and publish a consent banner in Salesforce CMS.
2. Setup → Landing Page Tracking → Select Banner.
3. Site Builder → Settings → Integrations: add and enable **Data Cloud**, and **Data Cloud Web Tracking Consent Banner**.
4. Publish the site (again after every banner change).

Without a banner (customer's legal decision):
1. Settings → Security & Privacy → **Relaxed CSP: Permit Access to Inline Scripts and Allowed Hosts**.
2. Integrations: add and enable **Data Cloud** only (not the consent banner integration).
3. Settings → Advanced → Edit Head Markup: dispatch the consent event:
   `document.dispatchEvent(new CustomEvent('experience_interaction',{bubbles:true,composed:true,detail:{name:'set-consent',value:true}}))`
4. Publish the site.

Custom domain: add a custom URL with path `/lp`. Check from code:
- `DigitalExperienceBundle site/<Marketing_Landing_Pages…>` → `sfdc_cms__appPage/mainAppPage/content.json`:
  `isRelaxedCSPLevel`, `headMarkup` (CSP level and head markup are deployable; the site integrations are UI-only).
- The rendered page should load the Data 360 Web SDK (`c360a…js`) at run time, and an Experience Cloud Event Connector
  behavioural data stream should exist.

## What lands in Data 360
- Each tracked email click → `WebEngagementEventsV2_…_DeviceToIndividualMatch` (`device-to-known`, device id → Individual).
- A `form-submit` engagement → `ssot__WebsiteEngagement__dlm` only with the Experience Cloud Event Connector behavioural
  stream, the site's Data Cloud integration, consent banner accepted, and the Web SDK in the same document as the form
  (console `sfdc_forms: web-tracking enabled`). It records that a submission happened, not the answers.
- GA4 streams also write to `ssot__WebsiteEngagement__dlm`; filter by `ssot__DataSourceObjectId__c`.

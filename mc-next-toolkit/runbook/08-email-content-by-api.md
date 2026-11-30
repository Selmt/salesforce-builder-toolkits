# 08 — Drag-and-drop emails by API (and migrating MCE emails)

How to create MC Next emails through the CMS Connect API so they open as normal, editable drag-and-drop emails in the
Email Builder, and what an automated MCE → MC Next migration can and cannot do. Learned on a retail production
org, 2026-10-31 (four MCE HTML and template-based emails converted into native-component drafts).

## The body the builder edits

```
POST /services/data/v67.0/connect/cms/contents
{ contentSpaceOrFolderId, contentType: "sfdc_cms__email", title,
  contentBody: { sfdc_cms:title, sfdc_cms:description, subjectLine, preheader, messagePurpose: "promotional",
                 lightning:brandSource {defaultBrandOption: sfdcBrand}, lightning:colorScheme, lightning:padding,
                 lightning:dataProviders [], lightning:expressions [],
                 sfdc_cms:block: { definition: sfdc_cms/rootContentBlock, children: [sections] } } }
```

Every block is `{definition, id (uuid), type: "block", attributes, children?}`. A single `lightning/html` block is
valid but is **not** drag-and-drop; build sections and columns instead.

| Block | Key attributes |
|---|---|
| `lightning/section` | `lightning:colorScheme {root, contrast, link}` (inherited by children), `lightning:padding`, `stackOnMobile` |
| `lightning/column` | `columnWidth` 1–12 (required); optional own `lightning:colorScheme` |
| `lightning/heading` | `text` (rich text), `level` 1–6, `align`, `lightning:typography` (`{!$brand.typography.heading.headingN}`) |
| `lightning/paragraph` | `text` (p, strong, em, a, br, ul/li), `align`, `lightning:typography`, optional `lightning:colorGroup {textColor, linkColor}` |
| `lightning/image` | `imageInfo {source: {type: "url", ref: "https://…"}, altText, overrideAltText}`, `linkUrl`, `imageFitConfig.width {unit px or %, value}`, `lightning:horizontalAlignment` |
| `lightning/button` | `text`, `uri` (both required), `lightning:buttonColorGroup {backgroundColor, borderColor, textColor}`, `width` |
| `lightning/divider` | `lineStyle`, `lineWeight`, `lineWidth` (required) |
| `lightning/html` | `rawHtml` — fallback only |

Schemas: the `lightning/types/bundle/blockType/lightning/<name>/schema.json` files of the base Lightning types. The server adds builder defaults on
save (`lightning:backgroundImage`, `reverseOrderOnMobile`); that is expected.

## Gotchas (2026-10-31)

| Symptom | Cause | Fix |
|---|---|---|
| Images need uploading? | No: `imageInfo.source {type: "url", ref: "https://…"}` with a public https URL is accepted | Reference the existing CDN URLs (for example MCE's image domain) directly |
| Colour rejected | Colours must be hex `^#[0-9a-fA-F]{3,6}$` | Convert rgb()/names to hex |
| Custom font can't be set | `lightning:typography.fontFamily` comes only from a brand (`allowCustom false`) | Create an MC Next brand; set colours per component until then |
| Read-back text shows `&lt;p&gt;`, `&amp;`, `&#61;` | GET returns rich text and URLs HTML-escaped | Unescape before reusing a read-back as a new body |
| PUT `variants/{id}` → `JSON_PARSER_ERROR` | `managedContentVariantId` in the body | Send only `{title, contentBody}` |
| `POST /connect/cms/folders` → 404 | Folder create/list endpoints are internal (UI tier). `GET /connect/cms/folders/{id}` works | Create folders by hand and move the drafts; record the source path in `sfdc_cms:description` |
| No "view in browser" merge field | Not in MC Next yet (Oct 2026) | Remove the link, keep a marked placeholder |
| Unsubscribe | MC Next merge field is `{!$link.EmailAddressOptOutUrl}` and needs an MC Next preference page | Or keep the customer's own consent-centre link with its token from Data 360 |
| Every image shows as a grey placeholder in the builder canvas and the preview, although the draft saved (manufacturing sandbox, 2026-11-02) | The canvas draws an external image only when `imageInfo.url` is set; the server did not derive it from `source.ref` | Send `imageInfo: {source: {type: "url", ref: U}, url: U, altText, overrideAltText}` |
| Images still blocked inside Lightning | The image host is not a CSP trusted site for `img-src` in that org (email clients are not affected) | Add a `CspTrustedSite` with `isApplicableToImgSrc` for the image domain |
| Migrated drafts already created without `imageInfo.url` (retail production org, 2026-11-05: 4 drafts, 48 images) | Same canvas rule; the server never adds `url` on read-back | Regenerate the payload with `url` and PUT it onto the variant; don't PUT the read-back (its text is HTML-escaped and would be double-escaped). Check the draft wasn't edited in the builder first (`lastModifiedDate`) |
| `CspTrustedSite` deploy to production fails: `testLevel of NoTestRun cannot be used in production`, and the default test run fails on the customer's own Apex (2026-11-05) | Production deploys always run tests | Create the record with the Tooling API (`sf data create record --use-tooling-api -s CspTrustedSite`); keep the metadata file in the repo |
| Preview or test pane still shows no cross-domain image after both fixes | Known bug (2026-09-02) | Check a delivered test email, not the preview |
| `INVALID_API_INPUT ... imageInfo.altText: null found, string expected` | `<img>` without `alt` parsed as null | Send `""` (and `overrideAltText: false`); replace file-name alt texts (`logo.png`) with words |
| A thin bar image is stretched to the full column | No `width` in the source HTML, so the converter fell back to 100% | Read the natural width from the image header and use px up to 560 |
| Big titles arrive as body text | Sizes sit on inline `<span style="font-size:60px">` inside `<p>` | Map inline size to `lightning/heading` (36px+ level 1, 22px+ level 2) |
| Headless 360 MCP slow / huge calls | `dispatch` carries the whole body inline (25–40 KB per email) | Fine for a few emails; use a script with an API session for batches |

## Migrating MCE emails: what converts

- **Automatic:** layout (table rows → sections, cells → columns 12/n), headings, paragraphs with links and
  bold/italic, images with links and widths, buttons with colours, subject, preheader, UTM parameters.
  Template-based MCE emails convert block by block in slot order.
- **Merge fields:** `%%EmailName_%%` → static name; `%%_SubscriberKey%%` → remove or replace with a Data 360 id;
  `%%xtyear%%` → static; `AttributeValue("X")` → activation attribute or Data Graph field (`runbook/07`);
  `%%view_email_url%%` → placeholder (see above).
- **Dropped on purpose:** `<head>` CSS (dark mode, media queries, font imports), Outlook VML fallbacks, `display:none`
  mobile variants. List them per email.
- **Needs a person:** folders, brand and font, unsubscribe route, a visual check in the builder, deleting the
  migration-note section.
- Keep block ids deterministic (uuid5 of email name + position) so a re-run reproduces the sent payload.

## Images: link them or copy them into CMS (2026-07 to 2026-11)

- **Linking is supported.** An image block can point at any public https URL. In the builder this is Image → Add
  image → New → **Add external asset**, which creates a CMS record that only holds the URL; the file stays on its host.
  By API, send `source.ref` and `url` as above. Needs the Trusted URL.
- **Copying into CMS needs a file upload.** CMS creates `sfdc_cms__image` only from a multipart
  `POST /connect/cms/contents` (file in `contentData`) or from a CMS import zip uploaded as a file. There is no
  create-from-URL and none planned; DAM Connect only stores the URL.
  The Headless 360 MCP sends JSON only, so upload with a script on an sf CLI or Connected App session.
- **Serving.** Images in the standard **Marketing Messages** channel are published publicly to the Salesforce CDN
  automatically. Use the URL CMS returns (`*.cdn.salesforce-experience.com/cms/delivery/media/...`), never a hand-built
  `*.my.salesforce.com` URL: those hit Core and count against the 50k/hour `HourlyManagedContentPublicRequests`
  limit, and images break past it.

### Conflicting guidance: link MCE images or copy them?

| Approach | When |
|---|---|
| **Recommended for a migration:** link the MCE image URLs first (`url` + Trusted URL), so drafts work at once; copy the images into CMS before the MCE account is switched off | MCE still running during the move |
| Copy into CMS straight away | MCE is being switched off soon, or the customer wants one asset library in CMS |
| Keep linking for good | Images live on the customer's own CDN or website, not on MCE's `image.*` domains |

MCE-hosted images (`image.<domain>` → `*.image-sap.sfmc-content.com`) most likely stop loading once the MCE account is
gone; this is inferred, not confirmed in field reports.

## Reusable blocks and templates (see also runbook 12)

- Insert a published `emailFragment` with `sfdc_cms/reusableContentBlock` and
  `attributes.content.definition = "@cms/<contentKey>"` (builder read-back 2026-10-30).
- Linked blocks have **no** local override. For campaign-editable shells use `sfdc_cms__emailTemplate` + Controlled
  Editing in the UI.
- Agentic Content does not consume a customer emailFragment library as modules (same runbook).

## Migrating Account Engagement emails (2026-11-02)

- **Where the HTML is:** `ListEmail` rows sent through Account Engagement (`SentVia = 'Pardot'`) have an empty
  `HtmlBody`. The body is on the linked `EmailContent` (`ListEmail.EmailContentId`), readable with
  `sf data query` against the CRM org. Emails built in the classic Account Engagement app have no `EmailContent`;
  their HTML is only in the Account Engagement API v5, and the sf CLI token is refused there (`code 49 Access
  Denied`, no `pardot_api` scope). Pick the latest sends that do have an `EmailContent`.
- **Layout:** Lightning email builder HTML (`contentbuilderBaseColumnRow` rows, `columnCell` columns) converts with
  the same table-to-section logic as MCE; 20 of 20 emails needed no HTML block.
- **Merge fields (Handlebars):** `{{#if Recipient.X}}…{{else}}fallback{{/if}}` → keep the fallback until a data graph
  exists and list it as a personalisation point; `{{{Unsubscribe}}}` → `{!$link.EmailAddressOptOutUrl}`;
  `{{{EmailPreferenceCenter_N}}}` → placeholder link; `{{View_Online}}` → remove the link; `{{Current_Year}}` →
  static year; `{{Recipient.Email}}` → data graph.
- Update a draft in place with `PUT /connect/cms/contents/variants/{variantId}` (`{title, contentBody}`) instead of
  creating a copy after each converter fix.

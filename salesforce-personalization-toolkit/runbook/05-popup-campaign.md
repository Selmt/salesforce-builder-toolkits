# 05 — Pop-up / banner campaign via API

End-to-end recipe that was built and verified on a healthcare-professional portal (Oct 2026). Everything except
targeting criteria and the connector's engagement tracking can be created by API.

Order: content schema → personalization point (+ decision) → transformer (experience template)
→ experience config (the WPM experience). Prerequisite: an active **real-time** profile data
graph (check `GET /ssot/data-graphs/{name}` → `status: ready`, type `realtime`).

All paths under `/services/data/v66.0`. The Data 360 MCP exposes the same calls as
`d360_p13n_*` tools.

## 1. Content schema (Manual Content)

`POST /personalization/personalization-schemas`

```json
{"name": "Popup_Content", "label": "Popup Content", "dataSpaceName": "default",
 "personalizationType": "ManualContent",
 "attributes": [{"name": "headline", "label": "Headline"}, {"name": "bodyText", "label": "Body Text"},
                {"name": "ctaLabel", "label": "CTA Label"}, {"name": "ctaUrl", "label": "CTA URL"},
                {"name": "imageUrl", "label": "Image URL"}]}
```

No `contentObject` needed for Manual Content. One generic schema can serve all pop-ups and banners.

## 2. Personalization point + decision

`POST /personalization/personalization-points`

```json
{"name": "Register_Popup", "label": "Register Popup", "dataSpaceName": "default",
 "profileDataGraphName": "<RT data graph>", "source": "PersonalizationApp",
 "isAuthenticationRequired": false, "schemaName": "Popup_Content",
 "decisions": [{"name": "Register_Invite", "label": "Register Invite", "state": "Live",
   "attributeValues": [{"attributeName": "headline", "value": "..."}, {"attributeName": "ctaUrl", "value": "/register"}]}]}
```

- **`criteria` cannot be set by API** ("Setting criteria is not allowed for non-UI tier requests").
  Create the decision without criteria (= always), then add targeting rules in the UI.
- Status goes `Processing` → `Active` within a minute.
- Targeting rules can only use attributes that are in the real-time data graph (Individual
  attributes such as Is Anonymous, specialty must be selected on the graph).

## 3. Transformer (experience template)

`POST /personalization/external-apps/transformers`

```json
{"name": "Popup_Modal", "label": "Popup Modal", "description": "<= 40 chars",
 "channel": "WebApp", "transformerType": "Handlebars", "isEnabled": true,
 "dataConnectors": ["<appSourceId>"], "dataSpace": "default", "schemaReference": "Popup_Content",
 "substitutionDefinitions": {
   "headline": {"label": "Headline", "description": "<= 40 chars", "configType": "SchemaPath",
                "defaultValue": "[attributes].[headline]", "overridable": true, "required": true}},
 "transformerTypeDetails": {"html": "<style>...</style><div class=\"popup\">{{subVar 'headline'}}</div>",
                            "disableAutoInjectionOfEngagementAttributes": false}}
```

- Variables: `defaultValue: "[attributes].[<attr>]"`, used in HTML as `{{subVar '<var>'}}`.
- **`description` fields are max 40 characters** (longer gacks with "data value too large").
- `GET /transformers/{id}` returns 404; use the list endpoint. The list returns the HTML
  entity-escaped — keep the create payload in the repo as the source of truth.
- The overlay method only injects the HTML; the template must bring its own backdrop, positioning
  and close button. Inline `onclick` handlers work; `<script>` tags don't.

## 4. Experience config (what WPM would create)

`POST /personalization/external-apps/{appSourceId}/personalization-experience-configs`

```json
{"name": "Home_Register_Popup", "label": "Home Register Popup", "description": "<= 40 chars",
 "isEnabled": true,
 "dataProvider": {"type": "PersonalizationPoint", "referenceType": "ApiName", "value": "Register_Popup",
                  "dataSpaceReferenceType": "ApiName", "dataSpaceValue": "default",
                  "groupByType": "DataGraph", "groupByReferenceType": "ApiName", "groupByValue": "<RT data graph>"},
 "sourceMatchers": [{"type": "PageType", "value": "Home_Page"}],
 "transformationConfig": {"renderIfEmpty": false, "when": "Immediately", "method": "AddOverlay",
                          "transformations": [{"transformerName": "Popup_Modal"}]},
 "displayUrl": "https://<site>/"}
```

- `when`: Immediately | ExitIntent | ElementClick | ScrollPercent (`whenValues.value` = selector or %).
- `method`: AddOverlay | ReplaceContentZoneContent | ReplaceElementContent | AddBeforeElement |
  AddAfterElement | ContentZoneHandler.
- The request schema advertises `transformations[].substitutions`, but the API rejects it
  ("Unrecognized field"); the response calls it `substitutionValues`. Omit it to use template defaults.
- Creating it publishes immediately into the beacon (CDN `max-age=120`, so allow 2 minutes).
- `engagementDestination` must reference a tracking event configured on the connector
  (Setup → Websites & Mobile Apps → connector → Personalization → Add Tracking Event); without it
  the SDK tags view/click with the default destination `Product`.

## 5. Consent: the first-visit trap

Personalization fetch requires tracking opt-in. On a first visit the sitemap initialises while the
cookie banner is open (opt-out), so the pop-up never shows on the landing page, and the landing page
view isn't sent either. Re-running `initSitemap` on opt-in is not enough, because the
Personalization module re-arms page matching only on `OnShutDown` and processes matches only after
`OnInitSitemap`, which a second `initSitemap` doesn't emit. Working pattern (in the sitemap, after
the first `initSitemap`):

```js
const hasTrackingOptIn = () => (SalesforceInteractions.getConsents() || [])
  .some((c) => (c.consent || c).status === SalesforceInteractions.ConsentStatus.OptIn);
if (!hasTrackingOptIn()) {
  const rerunOnOptIn = () => setTimeout(() => {   // updateConsents applies asynchronously
    if (!hasTrackingOptIn()) return;
    window.removeEventListener("OneTrustGroupsUpdated", rerunOnOptIn);
    const events = SalesforceInteractions.CustomEvents;
    document.dispatchEvent(new CustomEvent(events.OnShutDown, { detail: { message: "consent opt-in rerun" } }));
    document.dispatchEvent(new CustomEvent(events.OnInitSitemap, { detail: { sitemapConfig: config } }));
    SalesforceInteractions.initSitemap(config);
  }, 500);
  window.addEventListener("OneTrustGroupsUpdated", rerunOnOptIn);
}
```

Note `getConsents()` returns `{consent: {status}}` wrappers, not flat consent objects.

## 6. Verify

Playwright with a fresh context: load the page, accept the cookie banner, wait ~5 s, assert the
template root element exists; check the console for `handling personalization response`. Then
close it and reload to check returning-visitor behaviour. WPM preview:
`?sf_personalization_wpm&sf_personalization_wpm_env=prod_sandbox` (sandbox; needs the WPM
permission set and third-party cookies).

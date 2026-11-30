# 03 — Validation loop

Goal: prove each page type and action sends the intended event, with clean values, and that
the rows reach the DLO and DMOs. Only real SDK traffic counts.

## 1. Capture what the page sends

`templates/playwright_capture.py` hooks every request to `/web/events/{APP_SOURCE_ID}`, decodes
the body (`event=<urlencoded base64 JSON>` → `{"events": [...]}`), prints a short line per event
and appends the full event to a JSONL log.

Typical site handling built into `goto()`:
- HTTP basic auth on dev environments (`http_credentials`).
- Hosting interstitials (Pantheon "Continue").
- Cookie banner accept (OneTrust `#onetrust-accept-btn-handler`) — tracking consent gates sends.
- `storage_state` reuse for a logged-in session; delete it before testing the login form itself.

## 2. Inspect the DOM before writing selectors

For each page type, logged in and logged out, dump:
- `window.dataLayer` entries the sitemap reads,
- candidate elements: `video, audio, iframe, [class*=play], a[href$=".pdf"], a[download],
  a[href^="http"]:not([href*=<host>])`,
- `h1`, `document.title`.

## 3. Scripted journeys

1. **Registration** with a plus-alias address (`name+site1@domain`) so the user can confirm the
   double opt-in. Click checkboxes through their labels if the form library hides inputs. Wait
   for the success screen; expect `Registration Success` + `identity`.
2. **Login** with a fresh context; expect `Login Initiated`, `HCP Login Successful`, `identity`,
   `partyIdentification` with the platform user id.
3. **Browse** each page type; expect one page-view event with the right `interactionName` and
   `pageView=1`.
4. **Click** each action selector; expect the action event (no `pageView`). Force links to a new
   tab (or Meta-click) and close popups so the page stays.

## 4. Confirm in Data 360

```sql
-- engagement mix by interaction (per-type interactionName columns)
SELECT eventType__c,
       coalesce(websiteEngagement_interactionName__c, articleEngagement_interactionName__c,
                categoryEngagement_interactionName__c) AS interaction,
       count(*) AS c, max(dateTime__c) AS last
FROM <Behavioral DLO>__dll
WHERE eventType__c <> 'consentLog'
GROUP BY 1, 2 ORDER BY c DESC
```

Then check the DMOs (`ssot__WebsiteEngagement__dlm`, content engagement DMOs, `ssot__Individual__dlm`,
`ssot__ContactPointEmail__dlm`, `ssot__PartyIdentification__dlm`) for the test device/user.
Profile DLOs land on the next scheduled refresh (~1 h); engagement within minutes.

## 5. Audit questions to answer before building on top

- Does every page produce exactly one page view? (default page type has an interaction?)
- Are any event types/fields being sent that the schema does not declare?
- Are names/descriptions clean (no `&amp;`, `&#39;`, trailing spaces, "not set")?
- Do action selectors exist on the logged-in DOM?
- Are dev/local hosts polluting the data?
- Is every engagement DMO you need in the real-time data graph?

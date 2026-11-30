# Worked example — healthcare-professional (HCP) portal (Oct 2026)

A German-language healthcare-professional portal of a consumer-health brand (Drupal + Gigya login +
OneTrust + GTM data layer), Data 360 sandbox, one Website connector (`<Site>_Website`). The live
sitemap and schema live in the customer project repo.

## Data layer the sitemap reads

| Entry | Found by | Used for |
|---|---|---|
| Page entry | first item with `articleId` or `pageName` | page/article fields, `pageType === "ln_article"` |
| `interactionStudio` entry | item with `interactionStudio` | logged-in user: `userGigyaId`, names, profession, specialty, interests |
| `<site>_zone_pageview` | last item with `event === "<site>_zone_pageview"` | `siteInformation.business_area/category/segment`, `brand_name` |

## Final event inventory

| Page type | Interaction (page view) | Event type | Actions |
|---|---|---|---|
| Home | Home Page Visit | websiteEngagement | — (content zones incl. `Register_Popup`) |
| Login | Login Page Visit | websiteEngagement | Login Initiated, HCP Login Successful + identity + partyIdentification |
| Registration | Registration Page Visit | websiteEngagement | Registration Success + identity (on Gigya verification-sent screen) |
| Category (listing component) | Category Page Visit | categoryEngagement | — |
| Article (`pageType=ln_article`) | Article Page Visit | articleEngagement | Video Played, Podcast Played, Podcast Spotify Clicked, Material Downloaded, External Link Clicked |
| About / Contact / Request Sample (+ form, confirmation) | `<Page> Page Visit` | websiteEngagement | Contact Request Submitted, Sample Request Submitted + identity |
| Everything else | Page Visit | websiteEngagement | — |

Identity: Gigya UID sent as `partyIdentification` (`IDName` "MC Subscriber Key", `IDType`
"Person Identifier") because Marketing Cloud subscriber keys are Gigya UIDs and the identity
resolution ruleset matches on that party identification plus normalized email.

## Audit findings and fixes (before building use cases)

| Finding | Fix |
|---|---|
| Media/download listeners targeted `.play`, `.downloadpdf`, `.btn-download-podcast`; none exist on the logged-in DOM (real: `.content-play/.play-btn`, `a[href$=.pdf]`, `a.card-media` Spotify, `a.title--link`) | New selectors |
| Those actions used event types `mediaEngagement`, `contentDownload`, `linkClick`, which were not in the schema (dropped) | Sent as `articleEngagement` with the action as `interactionName` → lands in Article_Engagement with article + taxonomy fields, no `pageView` |
| `Request_Sample_Confirmation.isMatch` returned a never-settling `pageElementLoaded` → default page type never fired; Service & Tools and other pages sent nothing | URL gate + 1.5 s timeout; default page type now sends `Page Visit` |
| Interaction names `websiteEngagement`, `articleEngagement`, `loginwebsiteEngagement`, `registrationwebsiteEngagement` | Renamed to `<Page> Page Visit` |
| HTML entities / trailing spaces in article names and descriptions; taxonomy "brand not set" | `clean()` |
| Category page with empty `<h1>` and `<title>` → name null / "\| <Site name>" | Fallback chain h1 → title → URL slug (CMS title should still be filled) |
| `pageType` "Page" vs "page" | lower-case |
| Home sent `pageId` (not in schema) | removed |
| Earlier: identity stream PATCH created formula fields → stream unusable | Full teardown/recreate (see runbook 02) |

## Open items at time of writing

- `articleMedicalSpecialty` actually carries content format (Videos, Webinare, Artikel & Studien…).
  Keep, but document; consider a schema rename on a future rebuild.
- A podcast article's taxonomy reads an unrelated business area — likely a CMS tagging error.
- Local dev hosts (`*.lndo.site`) share the beacon and pollute data — decide whether to filter.
- WebsiteEngagement DMO not in the real-time data graph yet.
- DEBUG logging and console.log still on (build phase).

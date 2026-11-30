# 00 — Product map: the building blocks and channels

What Salesforce Personalization (SP) is made of beyond the Website connector, and what each block
needs from Data 360. Use it to scope a project before `01-solution-design.md`.

Statements below come from Salesforce product material unless marked **tested**; the
other runbooks hold what was built and verified. "Response templates" in older material are now
**content schemas**.

## 1. Data 360 foundation

| Block | What it does | Design consequence |
|---|---|---|
| Real-time ingestion | Web/mobile SDK, server-to-server endpoint or Ingestion API; events map to engagement DMOs | Track item views, add to cart, purchases, form submits, logins, bookings, sign-ups as engagement events |
| Real-time identity resolution | Exact or exact-normalized matching (normalized: email and phone only) on SDK data | There is no "real-time" setting on a ruleset. It runs in real time only when its **Unified Individual is the root of a real-time profile data graph**. Fuzzy rules act as exact in the real-time layer (fuzzy still runs in the lakehouse) |
| Profile data graph | Cross-channel view of the person | Everything on it can be used in targeting rules and by the decision engine. Root it on the Unified Individual (**tested**: targeting attributes must be selected on the graph, `05-popup-campaign.md`) |
| Item data graph | Business context: products, offers, articles | **Only what is modelled as an item data graph can be recommended.** A recommendations project needs one per item type |

## 2. Personalization building blocks

| Block | What it is | Rules worth knowing |
|---|---|---|
| Recommender | Picks which items a decision returns, built on an item data graph and a profile data graph | **Objective-based** (ML, optimises a metric: maximize revenue, clicks, add to carts, where-to-buy clicks) or **rules-based** (sorting on calculated insights: top sellers, most viewed, recently viewed, most recently published, co-browse, co-buy) |
| Recommender filters | Narrow the candidate items | Decision context (compare to an anchor item in the request context), static (fixed value or an SML dynamic context variable), profile data graph (compare item to profile attributes) |
| Engagement signal | Named event definition on an engagement DMO, optionally with conditions | Inputs to objective recommenders; also used in flows, experiments, attribution and calculated affinity |
| Engagement signal metric | Standard (count, sum, …) or compound (divide by) metric on a signal | Objectives support count and select-based metrics only |
| Content schema | What a business user can configure on a point, and what the decision response returns | **Manual content** (formerly dynamic content): string attributes, few data needs, the best first use case (**tested**, `05`). **Recommendations**: only DMOs with an item data graph can be picked; returned fields must also be on the item data graph used by the recommender; the primary key is always returned. Don't expose fields the client shouldn't see |
| Experience template | Renders a decision in a channel (web/mobile) without sitemap code | Global template repository to start from; **packaged in data kits** for reuse across orgs (API create: `05`, transformer) |
| Personalization point | A place in an experience that gets a decision | Data space and profile data graph decide which content schemas, recommenders and targeting attributes are available; recommenders must use the point's profile graph and return the schema's DMO. Can require authentication |
| Decision | Targeted content or recommender on a point | **Up to 25 per point**; highest-priority decision the visitor qualifies for wins; targeting rules are optional and run on the profile graph (UI only, **tested**, `05`) |
| Experiment | A/B/n test on a point | Primary metric picks the winner, secondary metrics show in analytics; cohorts with traffic splits; optional targeting. **An experiment outranks the point's decisions** |
| Path experiment | A/B paths in segment-triggered flows | Automatic winner selection sends traffic down the winning path |
| Campaign | Business-user flow that combines point, decisions and targeting for a channel | Web manual content first |
| Calculated affinity | Affinity scores per person on a DMO and its dimensions (product, brand, category, colour) | Creates calculated insights usable in segments, decision targeting, recommender filters and Agentforce. Send taxonomy fields on content events so they can be computed (`01`, section 2) |

## 3. Channels

| Channel | How |
|---|---|
| Web | Website connector + sitemap (`01`–`03`); business users place experiences with the Web Personalization Manager (page, element, render via template or element replace, tracking, preview) |
| Mobile app | Personalization module of the Unified Engagement SDK (iOS, Android), the same SDK as MC Engagement, MC Next and Data 360 |
| Agents | Standard Agentforce action "Get Personalized Recommendations", driven by the points and recommenders in the Personalization app; detects intent from the conversation. Adaptive websites change layout and content from agent conversations |
| Email | Rules-based dynamic content on any Email Builder component (MC Growth/Advanced) targeted on the profile graph; recommendations in MC Advanced from the same recommenders |
| Batch (MC Engagement) | Pick a segment and a point, generate decisions, activate them through DMO activation (MCE, S3, GCP, Azure, SFTP), read them in AMPscript from the data extension |
| Server-side | Any app can call the decisioning endpoint (for example an LWC on a Contact page); use point authentication and the authenticated decisioning endpoint |

Cross-channel: target web visits on UTM or URL context from email clicks, and reuse one profile graph
and one recommender across web, email and server-side so the experience stays consistent.

## 4. Measuring

- **Attribution**: standard and custom models for the value of a point (built on engagement signal metrics).
- **Experiment analytics**: which decisions performed best over time.
- **Pipeline dashboard**: usage and request volumes.

Plan the engagement signals and metrics at design time; experiments, objective recommenders and
attribution all need them.

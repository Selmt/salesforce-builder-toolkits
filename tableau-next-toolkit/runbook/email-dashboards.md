# Email campaign dashboards

What to show and how to keep the numbers honest. From one build (sandbox, 23 Dec 2026) plus web and Slack research of the
same day. "Built" means we made it and checked it against SQL.

## 1. Structure that worked (built)

| Tab | Content |
|---|---|
| Overview | Cards with the count behind each rate (delivered / sent, delivery rate / bounced, open rate / opened, click rate / clicked), delivered per week, one ranking by campaign, a table with all campaigns |
| Emails | One table: campaign, email, first send, sent, delivered and the three rates, sorted by delivered |
| Customer feedback | Survey link clickers, submissions, participation rate, funnel, table of reasons |

- **Filters:** campaign, email, segment, send date. Same widgets on every tab, no defaults.
- **Load every campaign, not a list of ids**, so new ones appear by themselves. Keep a flag column for the campaigns that
  have a survey, and let the survey tab, its rates and any emailed report read only those rows.
- **One row per campaign, email and recipient entry, dated by the send.** Opens and clicks then stay with their send, and
  a date filter cannot separate them (section 3).
- **Two accents:** one for email activity, one for survey answers.
- **Values repeated per row** (segment size, page views): `SUM({ INCLUDE [T].[Campaign_Id] : MAX([T].[Value]) })`
  (semantic-layer toolkit, `runbook/calculated-fields.md`).
- **Verify** the model against SQL per campaign, segment and email, then select each filter in the browser on each tab.

## 2. Rates and their names

| Rate | Formula |
|---|---|
| Delivery rate | (sends - bounces) / sends |
| Open rate | unique opens / delivered |
| Click rate | unique clicks / delivered |
| Click-Through Rate in Marketing Cloud Next | unique clicks / unique **opens** |
| Participation rate | submissions / delivered, survey campaigns only |

- Source for the Marketing Cloud Next formulas:
  [Salesforce Help](https://help.salesforce.com/s/articleView?id=sf.mktg_reporting_formula_reference.htm&language=en_US).
  Elsewhere "click-through rate" often means clicks / delivered, so print the denominator next to every rate.
- Name the survey rate and its base ("40 answers from 5,000 delivered"); a bare "response rate" is not acceptable to
  [AAPOR](https://aapor.org/wp-content/uploads/2023/05/Standards-Definitions-10th-edition.pdf).

## 3. Traps

- **Open rate is inflated.** Apple Mail loads images whether or not the person reads the email
  ([Apple](https://www.apple.com/legal/privacy/data/en/mail-privacy-protection/)); Litmus advises using it for trends only
  ([Litmus, Feb 2026](https://www.litmus.com/blog/email-metrics-that-matter-what-to-measure)). Lead and rank with click
  rate. Click-to-open rate has the same problem.
- **Bots click too.** Einstein Metrics Guard is reported to drop likely bot events for Marketing Cloud Next sends, but only to
  score them for Marketing Cloud Engagement data, where the dashboard must filter on the score (field, Oct 2026). It does not clean history. Find out
  which platform sends, whether it is on and since when, before comparing periods or platforms.
- **Rates below 0 or above 100 % on short ranges.** When each event is filtered by its own date, bounces and opens fall
  outside the day of their send ([Salesforce Help](https://help.salesforce.com/s/articleView?id=005408537&type=1)). Date
  everything by the send, as in section 1.
- **Rankings across very different volumes.** Set a minimum number delivered (`gen_viz.at_least`), or show delivered next
  to the rate.

## 4. Funnel

- Horizontal bars from one baseline, starting at Sent; not a centred funnel shape, which distorts small steps
  ([Graphtelling, Aug 2026](https://graphtelling.com/blog/funnel-chart-alternatives/)).
- A number with another unit (segment members against recipient entries) goes above the funnel as text, never as a step.
- Worth adding: the rate from step to step. Because opens are inflated, consider showing them beside the main path.
- Few survey answers: a table with counts reads well with one answer and with many; a chart does not.

# Dashboard design patterns

Choices that made dashboards readable and, more importantly, honest. Learned on executive and operational
dashboards for a consumer-goods service organisation (AI-assisted service, July 2026) and on sales and
adoption models (August to October 2026).

## 1. Narrative first

Plan each dashboard as a story before choosing charts: **KPIs** (where are we?) → **trends** (are we improving?)
→ **breakdowns** (where is it strong or weak?) → **drivers / correlations** (what explains it?). Put KPI cards
top-left (F-pattern) or across the top row (Z-pattern). Every chart answers one named question, and its label
says so in business words ("Response time, AI-assisted vs not, by month"), never a field name.

Layout patterns with exact slot counts (F-layout, Z-layout, performance overview): see the Tableau skills (`tableau-next-author`, dashboard patterns).

## 2. Chart choice

| Question | Chart |
|---|---|
| How does it trend? | Line; one line per segment for a comparison (multi-series) |
| Which category is biggest? | Horizontal bar, sorted descending |
| What is the composition by a second dimension? | Stacked bar |
| Where are the hotspots across two dimensions? | Heatmap |
| How do two measures relate? | Scatter |
| Few-slice share (fewer than 5 values) | Donut; otherwise a bar |
| One number with context | Native metric widget (see section 3) |

**Two dimensions and one measure: stacked bar or heatmap.** Use a **stacked bar** when the reader cares about
each row's total and its mix ("feature mix per market"). Use a **heatmap** when the reader is scanning a matrix
for the weak or strong cells ("which market lags on which feature"). Both were used on the same dashboard tab,
for those two different questions.

Cleanups that improved real dashboards:

- **Remove duplicates.** Two charts with the same dimension and measure that differ only in sort order are one
  chart.
- **Replace two-bar charts with KPI triples.** A bar chart with two categories (with / without a feature) reads
  better as three metric cards: value with, value without, and the difference.
- **Replace a blended trend with a split trend.** One line mixing both populations hides the effect; a
  multi-series line (one colour per population) answers "did it improve over time?" at a glance.
- **Sparse trends.** A line over 3 monthly points still reads correctly on a continuous axis; switch to bars
  only if the series stays that short.

## 3. KPI cards

- Use native **metric widgets** bound to semantic metrics; Text-mark visualizations do not show their title on a
  dashboard (`visualizations.md` section 6).
- **KPI triple** for any comparison: `<Measure> (with)`, `<Measure> (without)`, `<Measure> difference`. Build the
  three as calculated measures that share one honest flag dimension, then wrap each in a metric.
- Units go in the label (`(%)`, `(min)`, currency); cards cannot add suffixes.
- Set metric **sentiment** correctly: `SentimentTypeUpIsBad` for discounts, returns, at-risk counts, handling
  time, complaint counts. A green up-arrow on a growing at-risk count misleads.
- If the data has only one snapshot date, disable trend insights on the metrics and say "single snapshot" in the
  description; re-enable them when a second date lands.

## 4. Honest KPIs

Most of the effort on executive dashboards went into making the headline numbers defensible. Check each of these
before publishing.

**Signed KPIs.** If a "savings" or "reduction" measure can go negative, show it, and label it honestly. But
first check it is a real signal and not a confounded comparison.

**Confounded flags.** A flag named "AI vs non-AI" turned out to mean "has a chat session", a channel flag.
Comparing total case handling time on it made AI look slower, because chat cases are longer than email cases.
Fixes:

1. Build the split on the real usage flag (an EXISTS on the AI usage or feedback records), not on a proxy.
2. Compare like-for-like inside one channel (for example agent response time within messaging), which is where
   the feature actually acts.
3. Relabel any remaining proxy charts for what they are ("Chat vs non-chat") and demote them.

**Pre/post artefacts.** When the data predates a rollout by years, an all-time "with vs without" split compares
the present with history. Find the first usage date (MIN on the usage table), then scope both sides to the
rollout era. Date literals work in calculated measures: `[Case].[CreatedDate] >= #2025-01-01#`; confirm the
count changes compared with the unscoped measure. Prefer era-scoped measures (correct by construction) over
hoping a dashboard date filter reaches every metric card.

**Vanity denominators.** "Share handled with AI" over all-time, all-channel cases reads close to 0 %. Scope the
numerator and the denominator to the same era and the same eligible channel set.

**Outliers.** One 13-day outlier inflated a non-AI response-time baseline, so every "time saved" figure built on
it was a ceiling. Add a p95 or capped companion measure, or cap the outlier in the measure, and say which one
the card shows.

**Global totals labelled as local.** A FIXED level-of-detail measure on an object that is not joined into the
path returned the organisation-wide total (every request in every channel) under a channel-specific label. See
the semantic-layer toolkit, `runbook/calculated-fields.md`, "FIXED LOD scope".

**Data-blocked KPIs.** When a KPI needs data that is not captured (a confidence score that is never logged, a
field-history table that is not ingested), deliver the parts that exist, label the card or banner with what is
missing, and log the upstream gap. Do not fill the slot with a proxy that looks like the real thing.

**Caveat banners.** A one-line text widget under a KPI row ("Response time within messaging, AI era only, since
Jan 2025") prevents most misreadings. `templates/dashboard_full.json` includes one.

## 5. Filters and models

- A filter widget only slices widgets bound to the **same SDM** and a reachable field path. A filter on SDM A
  does not affect widgets on SDM B. Keep a dashboard on one model wherever possible.
- Metric widgets with `receiveFilterSource.filterMode: "all"` do receive filters, but an era or scope rule that
  matters for correctness belongs in the measure, not in a filter the user can clear.
- A visualization whose fields have **no join path** in the model either errors
  (`USER_ILLEGAL_ARGUMENT_RELATIONSHIP_NO_PATH_ERROR`) or, with `queryUnrelatedDataObjects: "Union"`, renders an
  unrelated blend. A chart of "acceptance rate by feature" whose feature dimension lived on a disconnected object
  was such a case: remove it or build the measure on the object that owns the dimension.
- Each card on a dashboard is its own single-measure query, so measures from different spokes of a model can sit
  side by side on a dashboard even though one combined query across those spokes fails.

## 6. Before you publish

- Every source object has rows (field-richness is not data-presence; a 0-row object gives "No results to show").
- Every visualization renders on its own; the dashboard was created after that.
- KPI cards are metric widgets with units in the labels and the right sentiment.
- Layout: canvas width set, no half-empty KPI row, a heading above every chart, long lists scrollable (section 7).
- Each comparison is like-for-like, era-scoped, and labelled for what the flag really means.
- Numbers on cards were reconciled against SQL on the raw data (the semantic-layer toolkit,
  `runbook/querying.md`, describes how).

## 7. Layout on the grid (Nov 2026)

Learned on an eight-page map dashboard (one map, filters and KPI cards per page) in a production org, checked
in the browser after each change. The grid is 48 columns of `rowHeight` 20 px; positions are
`(column, row, colspan, rowspan)`.

- **Canvas width.** The default layout (and `templates/dashboard_full.json`) has `maxWidth: 1200`, which shows
  the dashboard as a narrow column with grey margins on a normal screen. For map or multi-chart pages set
  `layouts[0].maxWidth` to 1600.
- **KPI row only when it fills.** Four or five metric cards make a row across the top (`colspan` 48 / n,
  `rowspan` 5; 6 rows leave empty space under the value). With one or two cards the row is mostly white space:
  put the cards at the top of the right-hand filter column instead and start the main chart directly under
  the header.
- **A heading on every chart.** Visualization widgets do not show the visualization's label, and
  `isTitleHidden: false` changes nothing (see `GOTCHAS.md`). Place a 2-row text widget (15 px, navy, left) above
  each chart and give the chart the remaining rows. Without it, the chart shows only a field header such as
  "Order Date".
- **Long category lists scroll, not squeeze.** Bar charts default to `style.fit: "Entire"`, which fits every
  category into the tile: 40 branches became unreadable. Use horizontal bars (`gen_viz.hbar`) with
  `fit: "Standard"` for more than about 12 categories; the chart then scrolls with normal bar height.
- **Sparse maps.** On maps where most locations have one or two records, a size range starting at 2 px and a
  pale sequential start colour make the map look empty. Start the size range at 4 px and the palette at a mid
  blue (`#5B8DEF` → `#032D60`).
- **Filters.** Up to about seven filters stack in one 12-column card column (`rowspan` 4 each); more go in two
  6-column columns. Long labels ("Has Open Opportunities") truncate at 6 columns: keep labels short.
  Never give a filter a default value on a multi-page dashboard (`GOTCHAS.md`, "Dashboard filters, period cards").
- **Check every placement** for overlaps and `column + colspan <= 48` before the PATCH (a few lines over the
  pages' widget lists), then screenshot each page; reading the page text alone does not show layout problems.

## 8. Make it look designed (Nov 2026)

Learned on a three-page marketing dashboard in a production org. The first build loaded without errors and was
still unreadable (55 markets squeezed into a heatmap, every chart default blue, field names as headers). It was
rebuilt in the frame of the org's built-in agent analytics app dashboard. Start there, not at the generator
defaults.

**Reference frame** (read from the built-in app dashboard with `GET /tableau/dashboards/{name}`):

| Element | Setting |
|---|---|
| Grid | `columnCount` 132, `rowHeight` 10, `maxWidth` 1650; layout style `backgroundColor` and `gutterColor` `#F3F3F3`, `cellSpacingX`/`Y` 2 |
| Filter bar | Container at (1, 1, 130, 4), white, `borderRadius` 16, border `#C9C9C9`; "Filter by:" text (14 px); per filter a label text (12 px, 11 columns) and the filter with `isLabelHidden: true` (15 columns, 2 rows) |
| Tabs | Buttons on the grey page, `borderEdges: ["bottom"]`: active `borderColor`/`fontColor` `#0250D9`, `borderWidth` 2; inactive `#C9C9C9` / `#5C5C5C`, width 1; a text widget with a bottom border fills the rest of the row |
| Page title | Text 28 px `#2e2e2e` on `#F3F3F3`, 4 rows |
| Content | One white container, `borderRadius` 12, border `#C9C9C9`, holding everything below the title |
| Section headings | Text 20 px `#181818`, 3 rows, above every chart or card row; a 2-row text widget with `borderEdges: ["top"]` between sections |
| Metric cards | `componentVisibility`: title and value only (`chart`, `details` false; `comparison` only when the time dimension makes "vs previous period" meaningful) |

**Second reference: the Marketing Intelligence app dashboards** (workspace `Marketing_Performance_Intelligence`,
installed with the app; read 2026-11-12). Use this frame for marketing and email dashboards:

| Element | Setting |
|---|---|
| Grid | `columnCount` 51, `rowHeight` 45, page `#F3F3F3`, `cellSpacingX`/`Y` 0 |
| Global filters | Top row, 7 columns × 1 row each, `widgetStyle.backgroundColor` `#F3F3F3`, label visible |
| Sections | White container, `borderRadius` 20, `borderEdges: []` (no border), 1 column margin; header text = title 20 px `#03234D` + one line 14 px `#03234D` saying what the section is for; the section's own filters top-right |
| Chart headings | 20 px `#2E2E2E` (or `#03234D`), 1 row, above each chart |
| Cards | One hero card (11 × 7: `chart` and `comparison` on) next to a grid of small cards (11 × 3 or 8 × 3, `comparison` on); `widgetStyle` border `#E5E5E5`, `borderEdges: ["all"]`, `borderRadius` 20 |
| Tabs | Button with `borderEdges: ["bottom"]`, `borderWidth` 4, `borderColor` `#0176D3`, font 16 px black |
| Charts | "Top-performing" bars three across (15 columns each, `fit: "Standard"`, stacked by activity type, sorted by the total); trends as lines by day and by month coloured by type; axis `NumberShort`; a metric switch through `MeasureValues`/`MeasureNames` plus a filter calculation |
| Detail table | Full width at the bottom, `layout: "Table"`, `fit: "RowHeadersWidth"`, header `backgroundColor` `#C9C9C9` |

**House style for every chart** (`scripts/gen_viz.py`):

- `house_style(body, color, compact, scroll)`: hides the field-name header that repeats the section heading,
  sets one deliberate colour, shows large numbers as `NumberShort` ("119.8 M"), and lets long category lists
  scroll (`fit: "Standard"`).
- Colour carries meaning: one colour for volumes, one for "up is good" rates, red for "up is bad" (bounce,
  opt-out, failures), grey for unknown or residual groups. Stacked parts get fixed colours with
  `customColors` on the Color encoding.
- Remove what is not the story: `exclude(body, field, ["Unknown"])` takes the residual group out of a ranking
  and a card reports its share instead ("Sends not classified 42.9 %"); `exclude(body, field)` drops empty
  values; `at_least(body, measure, n)` drops small groups whose rates are extreme by chance.
- Use the fact table's own dimension for a chart (the email table's market label, not the market lookup's),
  so members without data don't appear as empty rows. Dashboard filters on the lookup still apply through
  the join.
- Detail tables fill their tile with `fit: "RowHeadersWidth"` (grey headers: `fieldLabels` `backgroundColor`
  `#C9C9C9`). Where definitions are needed, a narrower table with a "How to read this" text panel beside it
  also works.

**Design review before calling a page done.** Screenshot every page, scrolled to the bottom as well, and check:

1. Every chart has a heading in business words; no field-name headers ("Market Label").
2. Colours mean something; nothing is just the default blue.
3. No chart squeezes more than about 15 categories into its tile.
4. Axis numbers are compact; no truncated tick labels ("100'0…").
5. No half-empty tiles: detail tables at `RowHeadersWidth`, or sized to content with a panel beside them; cards
   without empty space underneath.
6. The biggest bar or first row is a finding, not a data gap ("Unknown", "null", a raw code).
7. Every card has context (a share, a comparison, or a unit in the label).
8. Legends and stacks follow the reading order where the API allows it (manual sort is not supported, see
   `GOTCHAS.md`).

## 9. Outside review: what published guidance adds (Dec 2026)

Web research of 23 Dec 2026. Email rates, funnels and survey answers have their own file: `email-dashboards.md`.

- **Context on a card: one comparison, two at most**, for example the count behind a rate ([Stephen Few](https://perceptualedge.com/articles/Whitepapers/Rich_Data_Poor_Data.pdf)).
- **Few views per tab.** Tableau's advice for classic dashboards is two or three
  ([Tableau Help](https://help.tableau.com/current/pro/desktop/en-us/dashboards_best_practices.htm)). Fewer queries per page
  also load faster ([Salesforce Help](https://help.salesforce.com/s/articleView?id=analytics.tua_create_dashboard_add_page.htm&type=5)).
- **Titles.** A finding as headline suits a fixed page. On a filtered dashboard it turns false, so use a neutral title and
  put measure, unit and scope in the second line.
- **Contrast.** Bars need 3:1 against their background and normal text 4.5:1
  ([WCAG 1.4.11](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast)). Blue `#0176D3` has 4.6:1 on white. Orange
  `#DD7A01` has about 3.1:1 on white and 2.8:1 on `#F3F3F3`: use it for bars on white, never for text.
- **Colour is never the only signal** ([WCAG 1.4.1](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)): name the
  group in the label too.
- **Screen readers.** Charts are not reliably read out (viewer conformance report for v25.2, January 2026). Offer a table
  with the same numbers.
- **Unfinished period.** The current week or month looks like a drop: leave it out or say so.
- **Small groups.** Below a base of 30, show counts instead of percentages (the US health statistics standard suppresses
  them, [NCHS 2017](https://www.govinfo.gov/content/pkg/GOVPUB-HE20_6200-PURL-gpo92249/pdf/GOVPUB-HE20_6200-PURL-gpo92249.pdf)). In our
  build one delivered email made a campaign "100 %" and first in the ranking as soon as a week was selected.
- **Filters.** Two to four for managers; keep the selection visible and offer a reset.
- **Not found:** an official Tableau Next style guide, or a recommended number of charts per page.

## Conflicting guidance

| Topic | Recommended | Other guidance | When the other side applies |
|---|---|---|---|
| Table width | `fit: "RowHeadersWidth"` fills the tile (seen in the Marketing Intelligence app, confirmed by PATCH, 2026-11-12). | "`Standard` is the only fit a table accepts" (2026-11-11; only other guessed values had been tried). | `Standard` when the table should keep natural column widths. |
| Generator defaults vs a designed frame | Start from the org's best dashboard (section 8) and finish every body with `house_style()`. | `gen_viz.dashboard_multi()` defaults (48 columns, 1200 px, white page, default blue marks) are a minimal working body. | Only for a throwaway test dashboard. |
| Two dimensions + one measure | Stacked bar for composition (row totals and mix); heatmap for a hotspot matrix (finding weak or strong cells). | The vendor skill prefers a stacked bar in general (it dominates in 25 analysed production packages) and lists the heatmap as the alternative. | When the question is not clearly about hotspots, default to the stacked bar. |
| Fixed slot layouts | Compose the grid from the page's content (section 7): side cards for one or two KPIs, headings above charts. | The vendor skill's `f_layout` / `z_layout` / `performance_overview` patterns need exact counts of filters, metrics and charts. | When the page's content matches a pattern's slots exactly, the generator is faster. |
| Headings on charts | Text widgets above the chart (section 7), proven in our builds. | Native chart titles are generally available and are meant to replace them ([release page](https://www.tableau.com/products/new-features), Dec 2026). | After a test through REST; not on charts that a filter can empty, because the title then disappears (`GOTCHAS.md`, "Reported by others"). |
| Filters across semantic models | One model per dashboard (section 5). | The Summer '26 highlights list multi-model filtering (title seen only, conditions not read). | After a test in the org. |
| Number of filters per layout | Choose filters for the questions asked (typically 3 to 5). | The vendor's scripted layouts require exact counts (6 filters for F- and Z-layouts, 3 for performance overview). | Only when generating through those layout scripts. |

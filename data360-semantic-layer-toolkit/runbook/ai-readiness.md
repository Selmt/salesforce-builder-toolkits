# Making a model AI-ready

A model that people can query is not automatically one an agent answers well from. The last mile is: expose the
model to agents, give it a business context block, and write descriptions on every object and field. Agents
reach a model through the Tableau Next / Agentforce data-analysis action (`analyzeSemanticData`) and the
Tableau Next agent. Findings from June to October 2026.

**Scope note.** This file covers the semantic model's own descriptive fields. **Semantic enrichments** (business
rule statements attached to Data 360 objects and fields for the Data Q&A agent, formerly "semantic context") are a
different feature with a different API and UI; see `../../data360-semantic-enrichments-toolkit/`.

## 1. Model-level settings

`PATCH /services/data/v66.0/ssot/semantic/models/{model}` with a partial body (merged):

```json
{
  "agentEnabled": true,
  "description": "Sales orders, accounts and currency rates: net sales, discount, returns and order intake by region, channel and product group.",
  "businessPreferences": "PURPOSE: ...\nGRAIN & JOINS: ...",
  "categories": []
}
```

- `agentEnabled: true` exposes the model to agents. `isAiDrafted` is provenance ("drafted by AI"); it does not
  expose anything. After `agentEnabled` was set, models were queryable by the agent with no further activation.
- `categories` is a controlled enum, not free text. `["Sales"]` style values were rejected with
  `POST_BODY_PARSE_ERROR: Invalid value for Invalid Semantic Category: <value>`; send `[]` unless you know a valid
  value.
- `currency` comes back as an object (`{"useOrgDefault": true}`).
- Do **not** use the self-hosted MCP `d360_sdm_update` for this; it replaced the whole model and wiped its
  children (`locks-and-inheritance.md` section 4).

## 2. `businessPreferences`: the agent's context block

No length limit was observed. Use six headings (template: `templates/business_preferences.txt`):

```
PURPOSE: what the model answers and for whom; the headline measures.
GRAIN & JOINS: grain of each object and how they join; which joins fan out; which objects are reference only.
KEY DEFINITIONS: exact definitions of measures and terms, with thresholds.
SYNONYMS: user words mapped to model terms.
DATA CAVEATS: empty or partial sources, single snapshots, coverage of bridges, currencies without rates, fields
  that look usable but are not.
PREFERRED MEASURES: which measure to use by default for a given question, so the agent does not pick a
  near-duplicate.
```

Content that prevented wrong answers in real models:

- **Inversions.** A ladder level that describes how advanced a KPI is (not how mature the organisation is) made
  "advanced" levels score lower. Without an explicit statement, the agent read "advanced = good".
- **Grain traps.** "Do not add territory totals: an account can sit in several territories." "Local-currency
  amounts cannot be added across countries; use the converted measures."
- **Placeholder rows.** How many rows are placeholders, how they are recognised, and that measures already
  exclude them.
- **Snapshots.** "Only one snapshot date exists; no trend is meaningful."
- **Key formats and name variants** users type (country codes with two spellings, region names that roll up).
- **Reference tables not to aggregate through** (duplicated or many-to-many).
- **Which object to filter a measure through.** A count on one object (cases stored as opportunities) filtered by a
  field of another object (a brand on the sales lines) silently goes through that object's join and drops records
  that have no row there (Nov 2026: 3,744 instead of 3,780). Say which fields to filter it by ("use Account Country,
  never Sales fields") and that the measure already implies the brand.
- **Same names.** When several records share a display name (data-masked or generic names), rank by name and id so
  they are not added together.

## 3. Descriptions on objects and fields

Object and field descriptions are the agent's primary grounding surface. Write one for every data object, base
dimension, base measure, calculated field and metric:

- what the value is, its unit and currency, and how blanks are stored;
- for keys, what they join to;
- for date fields, whether this is the time anchor for a metric;
- for measures that can be misused, the rule ("never add across currencies").

Descriptions of existing base fields and data objects are changed with a **full-payload PUT** of the resource
(`GET`, set `description`, strip read-only fields, `PUT`); `PATCH` returns 405. `scripts/sdm_rest.py merge-put`
does this. Calculated fields and metrics take `description` on create; update them the same way.

## 4. Length limits and encoding

The server HTML-encodes stored text (`&` → `&amp;`, `'` → `&#39;`), and the 255-character limit is checked
differently on different resources:

| Where | Limit applies to | Practical rule |
|---|---|---|
| Model `description` | the raw input (a 94-character text with 51 `&` was accepted although it encodes to 298 characters). Over 255 raw characters, one build was rejected with `data value too large (max length=255)`, and another saw the description **silently truncated at 255** (Jul 2026) | Keep under 255 raw characters, GET the model after the write to check the stored text, and move detail to `businessPreferences`. |
| Calculated field and metric descriptions | the value **after double HTML-encoding**: one apostrophe becomes `&amp;#39;` and costs 9 characters, so a 200-character text with six apostrophes failed | Measure the double-encoded length before POST, or write descriptions with no apostrophes, ampersands, quotes or angle brackets. |
| Field descriptions (base and calculated) | confirmed: writes above 255 characters fail with `DataTruncated`; tracked as bugs (Aug 2026) | Same guard as above; keep longer explanations in `businessPreferences`. |
| `businessPreferences` | no limit observed | Put depth here. |

A safe client-side guard for field and metric descriptions:

```python
import html
def stored_len(text):
    return len(html.escape(html.escape(text, quote=True), quote=True))
assert stored_len(desc) <= 255
```

## 5. Labels and values

- Labels are business words; units in the label (`Net Sales (EUR)`, `Discount Rate (%)`).
- Calculated dimension values are short and stable (`Leading`, `On Track`, `Lagging`, `No Data`); thresholds go in
  the description. Prefix values with a number (`1. Initial`, `2. Embedded`) when their natural order is not
  alphabetical.
- Source values may be HTML-entity-encoded (`Representatives&#39; Activity`) or spelled two ways; a calculated
  dimension that normalises them improves every agent answer.

## 6. Growth and decline questions (Nov 2026)

Questions such as "which accounts grew most, last 3 months versus the 3 before" went wrong through
`analyzeSemanticData` in a customer production org: the analysis compared the periods itself and returned flipped signs
and wrong baselines (accounts that grew were listed as declining). Adding `PriorPeriod` / `PreviousYear` time
comparisons and top-contributor insights to the metrics did not change these answers.

What worked is one calculated measure per period plus a change measure, each with a date window relative to today, so
the comparison is part of the measure:

```
SUM(IF [Sales].[Billing_Date] >= DATEADD('month', -3, DATETRUNC('month', TODAY()))
       AND [Sales].[Billing_Date] < DATETRUNC('month', TODAY())
    THEN [Sales].[Net_Sales] ELSE 0 END)
```

`<Measure>_Last_3_Months_clc` (months -3 to -1), `<Measure>_Previous_3_Months_clc` (-6 to -4) and
`<Measure>_Change_3_Months_clc` (the difference); the same pattern with a record-type condition and `THEN 1` gives
counts. They cover complete calendar months, so the partial current month never distorts the trend. Ranked by the
change measure, the agent's answers matched SQL exactly.

Three things were still needed, all found by asking the same question several times:

- **The layer may still group the measures by month or fiscal month** of the date inside the formula, so every row shows
  0 for one of the periods. An instruction in the agent ("no grouping by date") did not stop it reliably; a
  `businessPreferences` paragraph did: name the measures, say they already compare two fixed periods, and that they
  are never grouped, split or filtered by a date field and never get a period-over-period comparison.
- **Don't put "no date filter" in the agent's example utterances.** The phrase leaked into ordinary ranking questions,
  which then lost their period and some of their other filters. Ask for the change measures with no period at all.
- **Scope the agent rule to growth, decline and change questions.** Without "and only these", a plain count for a year
  was answered with the change measures.

Keep the measures' descriptions explicit ("Sort descending for the fastest-growing, ascending for the
fastest-declining accounts"); the layer reads them when it picks the sort.

## 7. Check it

- `GET` the model and confirm `agentEnabled`, `businessPreferences` and descriptions are stored.
- Ask the agent the real questions, including each trap you wrote down ("which orgs are most advanced", "how is
  <country> doing" with a name variant). Compare with SQL.
- Re-run the questions after any model change.

## Conflicting guidance

| Topic | Recommended | Other guidance | When the other side applies |
|---|---|---|---|
| 255-character limit | Model description: measured on raw input. Calculated-field and metric descriptions: measured after double HTML-encoding (August 2026). | The vendor skill says the limit is measured on raw input and warns against encoding before measuring. | The vendor finding holds for the **model** description; for field and metric descriptions, measure the encoded length or avoid special characters. |
| Model description over 255 characters | Either rejected or silently truncated at 255 (Jul 2026); read the model back after every write. | Superseded: "256 plain characters were rejected with `data value too large`", stated as the only outcome. | Do not rely on an error to catch a long model description. |
| Context location | Model `businessPreferences` plus descriptions for the semantic model; semantic enrichments for Data 360 objects used by the Data Q&A agent. | Putting all rules into semantic enrichments. | When the consumer is the Data Q&A agent on DMOs rather than a semantic-model action. See the enrichments toolkit. |

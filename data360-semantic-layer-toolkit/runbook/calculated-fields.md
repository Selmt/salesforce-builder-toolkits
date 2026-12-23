# Calculated measures and dimensions

Model-level formulas: what the payload looks like, what the expression grammar accepts, and the patterns that
produced correct numbers. Grammar findings are dated; the parser is a Tableau-style calculation language, not
SQL.

## 1. Endpoints

| Operation | Method and path |
|---|---|
| List | `GET /ssot/semantic/models/{model}/calculated-measurements` / `.../calculated-dimensions` (envelope `{"items": [...]}`) |
| Create | `POST` to the same paths |
| Read / delete one | `GET` / `DELETE .../calculated-measurements/{apiName}` |
| Update one | `GET` it, change it, `PUT` the full body back (see "Conflicting guidance") |
| Validate the whole model | `POST /ssot/semantic/models/{model}/validate` |

## 2. Payloads

Calculated measure (full shape as accepted on v66.0):

```json
{
  "apiName": "Discount_Rate_clc",
  "label": "Discount Rate",
  "description": "Discounts divided by gross sales.",
  "expression": "IF SUM([Sales].[Gross_Amount]) = 0 THEN NULL ELSE -SUM([Sales].[Discount_Amount]) / SUM([Sales].[Gross_Amount]) END",
  "aggregationType": "UserAgg",
  "level": "AggregateFunction",
  "totalAggregationType": "Average",
  "dataType": "Number",
  "decimalPlace": 4,
  "displayCategory": "Continuous",
  "semanticDataType": "None",
  "directionality": "Up",
  "sentiment": "SentimentTypeUpIsBad",
  "filters": [],
  "isVisible": true,
  "isOverrideBase": false,
  "overriddenProperties": [],
  "shouldTreatNullsAsZeros": false,
  "sortOrder": "None"
}
```

Calculated dimension: same without the aggregation keys, with `level: "Row"`, `displayCategory: "Discrete"`,
and `dataType` `Text`, `Number`, `Boolean`, `Date` or `DateTime`.

**`aggregationType` and `level` must agree. This is the most important rule in the file**, because a mismatch
returns silently wrong numbers, not an error:

| Expression | `aggregationType` | `level` |
|---|---|---|
| Contains an aggregate (`SUM`, `AVG`, `COUNT`, `COUNTD`, `MIN`, `MAX`) | `UserAgg` | `AggregateFunction` |
| Combines other aggregate calculated measures only, e.g. `10 * [Score_clc]` | `UserAgg` | `AggregateFunction` |
| Row-level (no aggregate), e.g. `IF [T].[Won] THEN [T].[Amount] END` | `Sum`, `Avg`, `Count`, `Min`, `Max` | `Row` |

The server enforces part of this: a calculated field with `level: "AggregateFunction"` and any `aggregationType`
other than `UserAgg` is rejected with `AggregativeFunction-level calculated fields require UserAgg` (confirmed, Jul 2026).
The reverse mistake (`Sum` on a `Row`-level expression that already aggregates) is not caught.

`totalAggregationType` (how grand totals roll up) takes `Sum`, `Average`, ... and rejects `Avg` with
`POST_BODY_PARSE_ERROR: Invalid Semantic Aggregation Type: Avg`, even though `aggregationType` uses `Avg`.

`sentiment` accepts `SentimentTypeUpIsGood`, `SentimentTypeUpIsBad` and `SentimentTypeNone`; `SentimentTypeNeutral`
is rejected with `POST_BODY_PARSE_ERROR` (sandbox, 2026-11-25, v66.0). Keep `<`, `>`, `&` and `'` out of formula
string literals: `<` is saved as `&lt;` and shows up that way in query results (`GOTCHAS.md`, Formulas).

Naming: suffix calculated fields `_clc` and metrics `_mtc`, no `__`, letters/digits/underscores, at most 80
characters. A create on a name that exists fails (`DUPLICATE_API_NAME` / unique constraint); scripts should skip
existing names.

## 3. References

| What | Syntax |
|---|---|
| Field on a data object | `[Object].[Field]`, both parts are semantic apiNames: `[Sales].[Net_Amount]` |
| Another calculated field | unqualified: `[Net_Sales_clc]` (calculated fields are model-level) |
| Parameter | `[Parameters].[Metric_Choice_prm]` |
| Field inside a logical view | `[View_Or_Member].[Field]` as stored; formulas copied between models must be re-pointed |

A calculated field can reference another calculated field, so build small reusable pieces
(`Gross_Sales_clc`, then `Discount_Rate_clc` on top). Create dependencies first.

## 4. Grammar: accepted and rejected

| Construct | Status | Use instead |
|---|---|---|
| `IF c THEN a ELSEIF d THEN b ELSE e END` | accepted | |
| `IIF(c, a, b)` | accepted | |
| `CASE [T].[F] WHEN 'x' THEN 'X' ... ELSE 'Other' END` | accepted | |
| `ISNULL(x)`, `NOT ISNULL(x)`, `IFNULL(x, FALSE)` | accepted (live July, August and October 2026) | |
| `x IS NULL`, `x IS NOT NULL` | **rejected**: `mismatched input 'IS' expecting {THEN, AND, OR, ...}` | `ISNULL(x)`; for text also test `x = ''` |
| `ISBLANK(x)` | **rejected**: `Unsupported function: isblank` | `ISNULL(x) OR x = ''` |
| `COUNTD(x)` | accepted | |
| `COUNT(DISTINCT x)` | **rejected**: `mismatched input '[...]' expecting {AND, OR, IN, ...}` | `COUNTD(x)` |
| `x IN ('a','b')` inside `IIF(...)` | **rejected**: `mismatched input 'IIF' expecting {...}` | `x = 'a' OR x = 'b'` |
| `x LIKE '%p%'` | **rejected**: `mismatched input 'LIKE' expecting {THEN, ...}` | `CONTAINS(x, 'p')` (works inside `IF` and `IIF`) |
| `DATE_DIFF(a, b, 'HOUR')` | **rejected**: `Unsupported function: date_diff` | `DATEDIFF('hour', a, b)` (accepted) |
| `DATEPART`, `DATEADD`, `DATETRUNC`, `TODAY()`, `NOW()` | listed as supported (vendor skill, other references) | wrap `DATEPART` in `STR()` for a text dimension; validate before relying on it |
| Date literal `#2025-01-01#` | accepted | |
| `{ FIXED [T].[Key] : MAX([U].[X]) }` | accepted | see "FIXED LOD scope" |
| `SUM({ INCLUDE [T].[Key] : MAX([T].[Value]) })` | accepted and correct, also under dashboard filters (sandbox, 2026-12-23) | Adds a value that is repeated on every row once per key. The earlier pattern `SUM(IF [T].[Row] = { FIXED [T].[Key] : MIN([T].[Row]) } THEN ...)` can return 0 when a filter removes that one row |
| `FLOAT()`, `LEN()` | accepted (live) | |
| `STR()`, `UPPER()`, `LEFT()`, `ROUND()`, `ABS()` | listed as supported by the vendor skill | |
| `STR([T].[Year])` on a **Number** field | accepted, returns `'2026.000000000000000000'` (production, 2026-11-08); a dashboard filter on `'2026'` then matches nothing ("No results to show") | `STR(INT([T].[Year]))` returns `'2026'`. `STR(YEAR([T].[Date]))` is already clean |
| `100 * SUM(x) / ({ FIXED [T].[Year] : SUM(x) } / { FIXED [T].[Year] : COUNTD(y) })` | **rejected**: `Summary and row-level formulas cannot be directly composed` (production, 2026-11-08) | Wrap each FIXED part in an aggregate: `100 * SUM(x) / (MIN({ FIXED [T].[Year] : SUM(x) }) / MIN({ FIXED [T].[Year] : COUNTD(y) }))`, `UserAgg`. Result matched SQL to the rounding (index = branch total ÷ average branch total × 100) |
| `==` in a comparison | accepted in a live parameter switch | `=` is the usual form |
| A `(` inside a string literal, e.g. `'On Track (5-8)'` | **rejected**: the validator reads `Track (` as a function call | Keep member values plain (`'On Track'`); put ranges in the description |
| `SUMIF` | rejected (`Invalid function`) | `SUM(IF ... THEN ... ELSE 0 END)` |
| `FIND(x, 'p')`, `FIND(x, 'p', start)`, `MID(x, start, len)`, `DATE('2026-10-14')` | accepted and correct (production, 2026-10-25) | Parses a value out of a JSON text column: `DATE(MID(x, FIND(x, '202', FIND(x, 'StartDateTime')), 10))` |
| `&` inside a `FIND` search literal, e.g. `FIND(x, 'Key&quot;:&quot;')` against HTML-escaped JSON | **accepted, then silently finds nothing** (production, 2026-10-25); a field built on it is `NULL` on every row | Anchor on a plain token and search forward from it (pattern above). Offset arithmetic from the match position did not land where expected either; prefer a second `FIND` |
| `DATEPARSE('yyyy-MM-dd', x)` | **failed at query time** on a computed substring (`QUERY_EXECUTOR ... not a valid instance for the pattern YYYY`, 2026-10-25) | `DATE(x)` on a `yyyy-MM-dd` string |

When a formula fails, the error lists the tokens the parser expected (`expecting {...}`); rewrite with those.
`d360_sdm_validate` and `d360_sdm_formula_metadata` (self-hosted MCP) or `POST .../validate` check a model
before anything is published.

## 5. Nulls and blanks

Text fields in Data 360 often store a blank as an empty string rather than a SQL NULL, so test both:

```
IF ISNULL([Sales].[Channel_Code]) OR [Sales].[Channel_Code] = '' THEN 'No channel recorded' ELSE [Sales].[Channel_Code] END
```

`AVG` and `COUNT` ignore NULLs, so a measure over a nullable score excludes unscored rows without an extra filter.
To mark placeholder rows, prefer a structural NULL (`ISNULL([T].[Level])`) over matching a display string, which
may be HTML-entity-encoded or inconsistently cased in the source.

## 6. Patterns

**Conditional count.** `SUM(IF [Visit].[Status] = 'Completed' THEN 1 ELSE 0 END)` or
`COUNTD(IIF(CONTAINS([U].[Feature], 'Summary'), [U].[Id], NULL))`.

**Ratio with a zero guard.** `IF SUM([B]) = 0 THEN NULL ELSE SUM([A]) / SUM([B]) END`, `UserAgg`.

**Sign flip for amounts stored negative.** `-SUM([Sales].[Discount_Amount])`, labelled as a positive amount.

**Era scope.** `COUNTD(IF [Case].[CreatedDate] >= #2025-01-01# THEN [Case].[Id] END)`. Scope numerator and
denominator the same way.

**Split for a comparison (KPI triple).** One flag dimension, then measures restricted to each side and a delta:

```
AI_Assisted_clc      (dimension)  IF ISNULL({ FIXED [Session].[Id] : MAX([AI_Usage].[Id]) }) THEN 'Not AI-assisted' ELSE 'AI-assisted' END
Avg_RT_AI_clc        (measure)    AVG(IF [AI_Assisted_clc] = 'AI-assisted' THEN [Session].[Response_Time_sec] END)
Avg_RT_Non_AI_clc    (measure)    AVG(IF [AI_Assisted_clc] = 'Not AI-assisted' THEN [Session].[Response_Time_sec] END)
RT_Delta_Pct_clc     (measure)    100 * ([Avg_RT_Non_AI_clc] - [Avg_RT_AI_clc]) / [Avg_RT_Non_AI_clc]
```

**Percent display.** No percent data type exists (`semanticDataType` rejects `Percent`, `Percentage`, `Rate`,
`Ratio`). Create `[Ratio_clc] * 100` and put `(%)` in the label, but only if the base is a 0-1 fraction; a base
already scaled to 0-100 becomes 100 times too large. For a base that is already 0-100, bind the metric to it
directly, or create an identity display measure `[Pct_clc] * 1.0` if you want every card to follow one
`_Display` naming convention.

**Parameter switch.**
`IF [Parameters].[Metric_Choice_prm] == "Escalation Rate" THEN [Escalation_Rate_clc] ELSEIF ... END`.

**Dated currency conversion.** With `Sales` joined `ManyToMany` to `Currency_Rate` on currency code (one rate row
per validity period, rate expressed per unit of the corporate currency):

```
SUM(IF (ISNULL([Currency_Rate].[Valid_From]) OR [Sales].[Billing_Date] >= [Currency_Rate].[Valid_From])
   AND (ISNULL([Currency_Rate].[Valid_Until]) OR [Sales].[Billing_Date] <  [Currency_Rate].[Valid_Until])
    THEN [Sales].[Net_Amount] / [Currency_Rate].[Rate_Per_Corporate_Unit] ELSE 0 END)
```

The condition keeps exactly one rate row per sales line, so the many-to-many join adds no duplicates. Currencies
without a rate drop out; say so in the description. Local-currency measures must not be added across
currencies; tell the agent in `businessPreferences`.

**Date as a readable, sortable label** (production, 2026-11-09). `STR(DATETRUNC('day', [Order].[Created_Date]))`
returns `2026-11-02 00:00:00+01`, which shows as rotated timestamps on a bar axis.
`LEFT(STR(DATETRUNC('day', [Order].[Created_Date])), 10)` returns `2026-11-02`, which sorts correctly.

**Period buckets relative to today.** `IF DATETRUNC('day', d) = DATETRUNC('day', NOW()) THEN 'Today' ELSEIF
DATETRUNC('day', d) >= DATEADD('day', -6, DATETRUNC('day', NOW())) THEN 'Last 7 days' ELSE 'Earlier' END`. Use `-6`,
not `-7`: with `-7`, "Today" plus "Last 7 days" covered eight days. Filter charts and metrics on the bucket instead
of building "today" measures, which return a zero row for every member (Tableau Next toolkit, `GOTCHAS.md`).

**Short display labels for long names.** Role-playing copies of a branch or account object often carry names such
as `780 / Zürich - Company`. A calculated dimension per role (`<Role>_Short_clc`) gives `Zürich`, and names nulls so
charts don't show "null":

```
IF ISNULL(n) THEN 'No branch'
ELSEIF FIND(n, ' - ') > 0 THEN TRIM(MID(n, FIND(n, '/') + 2, FIND(n, ' - ') - FIND(n, '/') - 2))
ELSEIF FIND(n, '  ') > 0 THEN TRIM(MID(n, FIND(n, '/') + 2, FIND(n, '  ') - FIND(n, '/') - 2))
ELSE TRIM(MID(n, FIND(n, '/') + 2, 30)) END
```

`n` stands for the full field reference (`[Opportunity_Branch].[Opportunity_Branch_Name]`), written out each time.
Query the result once (`ROW_GROUPING` on the new dimension) to confirm the names before using it in charts.

**Fan-out-safe hub counts.** `COUNTD([Case].[Id])` rather than `COUNT([Case].[Id])` once Case has one-to-many
spokes.

**Do not compute in SDM what it cannot express.** Timestamp-proximity joins, per-day aggregates feeding a
ratio of different grains, or anything needing `DATE_DIFF` across unjoined objects belong in a Data Transform or
Calculated Insight, then join the result into the model.

## 7. FIXED LOD scope

A `{ FIXED [Object].[Key] : ... }` expression on an object that is **not on the join path** of the rest of the
query is evaluated over that whole object. In one model, "tokens used in messaging" was a FIXED expression on a
gateway-request object hanging off the hub; it returned the organisation-wide total for every channel (the value
matched `SELECT SUM(...)` over the entire table). Moving the request object into the messaging logical view, and
deduplicating per request inside it, gave the correct channel-scoped value. Always reconcile a FIXED measure
against SQL filtered to the scope its label claims.

## Conflicting guidance

| Topic | Recommended | Other guidance | When the other side applies |
|---|---|---|---|
| Nulls and distinct counts | `ISNULL()` (plus `= ''` for text) and `COUNTD()`. Never SQL `IS NULL` or `COUNT(DISTINCT ...)`. Used live in August and October 2026 and in the same service model after July 2026, where hub counts were later switched from `COUNT` to `COUNTD`. | July 2026 notes said to rewrite `IS NULL` as `= ''` and `COUNT(DISTINCT x)` as plain `COUNT(x)`. | `= ''` alone is right only for text fields where blanks are stored as empty strings. Plain `COUNT` equals a distinct count only on a primary key with no fan-out. |
| Update method | GET, change, `PUT` the complete body (the method confirmed for metrics, base fields, data objects and relationships). | One reference says `PATCH` (partial) for calculated measures and `PUT` for calculated dimensions. | `PUT` with the full body worked on calculated measures (sandbox, 2026-12-23). If it is refused in your org, try `PATCH` with the full body; never send a partial body without re-reading the result. |
| Endpoint names | `.../calculated-measurements` and `.../calculated-dimensions` (live reads and writes, July to October 2026). | One reference table lists `/calc-measures` and `/calc-dimensions`. | Not observed working; those look like MCP tool names, not REST paths. |
| Decimal key | `decimalPlace` (singular, as returned by GET and accepted on POST). | One reference uses `decimalPlaces` on base measures. | `decimalPlaces` is the key inside visualization `numberFormatInfo`, not in the semantic layer. |
| Expression key | `expression` (REST). | One self-hosted MCP payload used `formulaExpression`. | Only through that MCP tool; check its `payload_examples`. |
| `_clc` / `_mtc` suffixes | Use them as a naming convention. | The vendor skill reports the API rejects names without the suffix; several live models (2026) hold calculated fields without it. | Behaviour may differ by release; scripts should not depend on either. |
| `totalAggregationType` values | `Average` (live August 2026). | The aggregation enum elsewhere uses `Avg`. | `Avg` applies to `aggregationType` only. |

More function references and composite KPI formulas: see the Tableau skills (`tableau-semantic-authoring`, `references/tableau-functions.md`).

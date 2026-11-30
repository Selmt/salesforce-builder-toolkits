# Worked example: a sales model with dated currency conversion

A generic version of sales and customer models built for two commercial organisations (August to October 2026). It shows the full build order from the runbooks on one small model: controlled field names, a
many-to-one and a many-to-many relationship, calculated measures that convert local currency at the rate valid on
each billing date, metrics with an identifying dimension, AI-readiness, and verification.

`build_sales_sdm.py` is idempotent: it prints every payload by default and, with `--apply`, creates only what is
missing.

## Model

```
Sales (Sales_Order_Line__dlm) ──ManyToOne──> Account (ssot__Account__dlm)
      │
      └──ManyToMany on currency──> Currency_Rate (Currency_Rate__dlm, one row per validity period)
```

| Step | What is created |
|---|---|
| model | `Sales_SDM` with `Sales` as the single anchor object, `shouldIncludeAllFields: false` |
| objects | `Account`, `Currency_Rate`, one call each |
| fields | 15 base fields bound by hand with clean apiNames and descriptions; numeric base measures use `Sum` |
| relationships | `Sales_to_Account` (ManyToOne), `Sales_to_Currency_Rate` (ManyToMany) |
| calcs | `Net_Sales_EUR_clc`, `Gross_Sales_EUR_clc`, `Discount_EUR_clc`, `Discount_Rate_Pct_clc`, `Buying_Customers_clc`, `Order_Channel_clc` |
| metrics | `Net_Sales_EUR_mtc` (UpIsGood), `Discount_Rate_Pct_mtc` (UpIsBad), both on `Billing_Date`, identified by `Account_Region` |

## Run

```bash
python3 build_sales_sdm.py                         # inspect payloads, no org needed
python3 build_sales_sdm.py -o <alias> --apply      # after confirming the alias in .sf/config.json
python3 ../../scripts/sdm_rest.py -o <alias> validate Sales_SDM
```

Then make it AI-ready (`templates/model_ai_readiness_patch.json`, `templates/business_preferences.txt`), register it
in a Tableau Next workspace if dashboards will use it, and verify.

## Things this example demonstrates

- **Dated conversion without duplicates.** The many-to-many join returns one row per rate period; each converted
  measure keeps only the period valid on the billing date (`VALID` in the script). Currencies without a rate drop
  out; say so in the description and in `businessPreferences`.
- **Measures built on measures.** `Discount_Rate_Pct_clc` references `[Discount_EUR_clc]` and
  `[Gross_Sales_EUR_clc]` unqualified, guards against division by zero, and is already scaled 0 to 100, so no
  `* 100` display measure is needed (and adding one would be wrong).
- **Blank handling.** `Order_Channel_clc` tests `ISNULL(...) OR ... = ''`.
- **Metrics the UI can open.** Each metric has `identifyingDimension` nested in `insightsSettings` and listed in
  `additionalDimensions`, a business time anchor, and the right sentiment.

## Verification to run after the build

| Check | Query |
|---|---|
| Local totals | SQL `SUM(NetAmount__c)` per currency on the DMO = semantic `SUM(Net_Amount)` grouped by `Sales_Currency` |
| Conversion | SQL join of lines to the rate valid on the billing date, `SUM(amount / rate)` = `Net_Sales_EUR_clc` (differences only from rounding) |
| Single-country cross-check | for one country, converted total x its rate = local total |
| No fan-out | row count and `SUM(Net_Amount)` ungrouped = grouped by `Account_Region` (summed) |
| Join coverage | share of sales lines whose account matched; state it in `businessPreferences` |
| Metric | metric headline for one month = `Net_Sales_EUR_clc` for that month |

Queries go through `templates/semantic_query_gateway.json` (`sdm_rest.py query`) and SQL through
`/ssot/query`; see `runbook/querying.md`.

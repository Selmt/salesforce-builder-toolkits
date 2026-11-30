#!/usr/bin/env python3
"""Worked example: idempotent build of a generic Sales_SDM over REST.

Prints every payload by default (dry run). With --apply it creates what is missing and skips what exists.

    python build_sales_sdm.py                       # dry run, no org needed
    python build_sales_sdm.py -o ALIAS --apply      # build (confirm the alias first)
    python build_sales_sdm.py -o ALIAS --apply --only calcs

Source DMOs assumed: Sales_Order_Line__dlm (one row per invoiced line, local currency),
ssot__Account__dlm, Currency_Rate__dlm (one row per currency and validity period, rate per 1 EUR).
Adjust OBJECTS / FIELDS to your org's DMO field names.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))

MODEL = "Sales_SDM"

OBJECTS = [  # (apiName, label, source, description)
    ("Sales", "Sales Line", "Sales_Order_Line__dlm",
     "One row per invoiced order line, amounts in local currency."),
    ("Account", "Account", "ssot__Account__dlm", "Customer accounts; one row per account."),
    ("Currency_Rate", "Currency Rate (per EUR)", "Currency_Rate__dlm",
     "Dated exchange rates: one row per currency and validity period."),
]

D, M = "dimensions", "measurements"
FIELDS = {  # object: [(kind, apiName, source column, label, dataType, description)]
    "Sales": [
        (D, "Sales_Account_Id", "AccountId__c", "Account Id", "Text", "Ordering account; joins to Account Id."),
        (D, "Sales_Currency", "CurrencyIsoCode__c", "Currency", "Text", "Local currency of the amounts."),
        (D, "Billing_Date", "BillingDate__c", "Billing Date", "DateTime", "Invoice date; time anchor for sales metrics."),
        (D, "Channel_Code", "OrderChannel__c", "Channel Code", "Text", "Order channel code; blank when not recorded."),
        (D, "Product_Group", "ProductGroup__c", "Product Group", "Text", "Product group of the line."),
        (M, "Net_Amount", "NetAmount__c", "Net Amount (LC)", "Number", "Invoiced net amount in local currency."),
        (M, "Gross_Amount", "GrossAmount__c", "Gross Amount (LC)", "Number", "Invoiced gross amount in local currency."),
        (M, "Discount_Amount", "DiscountAmount__c", "Discount Amount (LC)", "Number", "Discounts in local currency, stored negative."),
    ],
    "Account": [
        (D, "Account_Id", "ssot__Id__c", "Account Id", "Text", "Account record Id."),
        (D, "Account_Name", "ssot__Name__c", "Account Name", "Text", "Account name."),
        (D, "Account_Region", "Region__c", "Region", "Text", "Sales region of the account."),
    ],
    "Currency_Rate": [
        (D, "Rate_Currency", "IsoCode__c", "Rate Currency", "Text", "Currency converted from; joins to Sales Currency."),
        (D, "Valid_From", "StartDate__c", "Valid From", "DateTime", "First day the rate applies."),
        (D, "Valid_Until", "NextStartDate__c", "Valid Until", "DateTime", "Day the next rate starts."),
        (M, "Rate_Per_EUR", "ConversionRate__c", "Rate per EUR", "Number", "Units of the currency per 1 EUR."),
    ],
}

RELATIONSHIPS = [  # (left, left key, right, right key, cardinality)
    ("Sales", "Sales_Account_Id", "Account", "Account_Id", "ManyToOne"),
    ("Sales", "Sales_Currency", "Currency_Rate", "Rate_Currency", "ManyToMany"),
]

VALID = ("(ISNULL([Currency_Rate].[Valid_From]) OR [Sales].[Billing_Date] >= [Currency_Rate].[Valid_From]) AND "
         "(ISNULL([Currency_Rate].[Valid_Until]) OR [Sales].[Billing_Date] < [Currency_Rate].[Valid_Until])")


def eur(field, sign=""):
    return f"{sign}SUM(IF {VALID} THEN [Sales].[{field}] / [Currency_Rate].[Rate_Per_EUR] ELSE 0 END)"


CALCS = [  # (kind, apiName, label, expression, totalAggregationType or None for dims, description, sentiment)
    ("m", "Net_Sales_EUR_clc", "Net Sales (EUR)", eur("Net_Amount"), "Sum",
     "Net sales converted to EUR at the rate valid on the billing date. Addable across countries.", "SentimentTypeUpIsGood"),
    ("m", "Gross_Sales_EUR_clc", "Gross Sales (EUR)", eur("Gross_Amount"), "Sum",
     "Gross sales in EUR at the dated rate.", "SentimentTypeUpIsGood"),
    ("m", "Discount_EUR_clc", "Discount (EUR)", eur("Discount_Amount", "-"), "Sum",
     "Discounts in EUR at the dated rate, shown positive.", "SentimentTypeUpIsBad"),
    ("m", "Discount_Rate_Pct_clc", "Discount Rate (%)",
     "IF [Gross_Sales_EUR_clc] = 0 THEN NULL ELSE 100 * [Discount_EUR_clc] / [Gross_Sales_EUR_clc] END", "Average",
     "Discount divided by gross sales, as 0 to 100.", "SentimentTypeUpIsBad"),
    ("m", "Buying_Customers_clc", "Buying Customers", "COUNTD([Sales].[Sales_Account_Id])", "Sum",
     "Distinct accounts with invoiced lines.", "SentimentTypeUpIsGood"),
    ("d", "Order_Channel_clc", "Order Channel",
     "IF ISNULL([Sales].[Channel_Code]) OR [Sales].[Channel_Code] = '' THEN 'No channel recorded' "
     "ELSEIF [Sales].[Channel_Code] = 'WEB' THEN 'Web shop' ELSE [Sales].[Channel_Code] END", None,
     "Web shop, No channel recorded, or the channel code as given.", None),
]

METRICS = [  # (apiName, label, calc, time object, time field, [(object, field)], sentiment)
    ("Net_Sales_EUR_mtc", "Net Sales (EUR)", "Net_Sales_EUR_clc", "Sales", "Billing_Date",
     [("Account", "Account_Region"), ("Sales", "Product_Group"), ("Account", "Account_Name")], "SentimentTypeUpIsGood"),
    ("Discount_Rate_Pct_mtc", "Discount Rate (%)", "Discount_Rate_Pct_clc", "Sales", "Billing_Date",
     [("Account", "Account_Region"), ("Sales", "Product_Group")], "SentimentTypeUpIsBad"),
]


def ref(o, f):
    return {"tableFieldReference": {"tableApiName": o, "fieldApiName": f}}


def payloads():
    first = OBJECTS[0]
    yield "model", "POST", "", {
        "apiName": MODEL, "label": "Sales", "dataspace": "default",
        "semanticDataObjects": [{"apiName": first[0], "label": first[1], "dataObjectName": first[2],
                                 "dataObjectType": "Dmo", "tableType": "Standard",
                                 "shouldIncludeAllFields": False, "description": first[3]}]}
    for api, label, src, desc in OBJECTS[1:]:
        yield "objects", "POST", f"{MODEL}/data-objects", {
            "apiName": api, "label": label, "dataObjectName": src, "dataObjectType": "Dmo",
            "tableType": "Standard", "shouldIncludeAllFields": False, "description": desc}
    for obj, specs in FIELDS.items():
        for kind, api, src, label, dtype, desc in specs:
            body = {"apiName": api, "label": label, "dataObjectFieldName": src, "dataType": dtype,
                    "description": desc}
            if kind == M:
                body.update(aggregationType="Sum", decimalPlace=2, displayCategory="Continuous")
            else:
                body["displayCategory"] = "Discrete"
            yield "fields", "POST", f"{MODEL}/data-objects/{obj}/{kind}", body
    for lo, lf, ro, rf, card in RELATIONSHIPS:
        yield "relationships", "POST", f"{MODEL}/relationships", {
            "apiName": f"{lo}_to_{ro}", "label": f"{lo} : {ro}",
            "leftSemanticDefinitionApiName": lo, "rightSemanticDefinitionApiName": ro,
            "cardinality": card, "joinType": "Auto",
            "criteria": [{"joinOperator": "Equals", "leftFieldType": "TableField", "leftSemanticFieldApiName": lf,
                          "rightFieldType": "TableField", "rightSemanticFieldApiName": rf}]}
    for kind, api, label, expr, total, desc, sentiment in CALCS:
        if kind == "m":
            yield "calcs", "POST", f"{MODEL}/calculated-measurements", {
                "apiName": api, "label": label, "description": desc, "expression": expr,
                "aggregationType": "UserAgg", "level": "AggregateFunction", "totalAggregationType": total,
                "dataType": "Number", "decimalPlace": 2, "displayCategory": "Continuous",
                "semanticDataType": "None", "sentiment": sentiment, "filters": [], "isVisible": True}
        else:
            yield "calcs", "POST", f"{MODEL}/calculated-dimensions", {
                "apiName": api, "label": label, "description": desc, "expression": expr,
                "dataType": "Text", "displayCategory": "Discrete", "level": "Row",
                "semanticDataType": "None", "filters": [], "isVisible": True}
    for api, label, calc, to, tf, dims, sentiment in METRICS:
        dim_refs = [ref(o, f) for o, f in dims]
        yield "metrics", "POST", f"{MODEL}/metrics", {
            "apiName": api, "label": label, "aggregationType": "UserAgg",
            "measurementReference": {"calculatedFieldApiName": calc},
            "timeDimensionReference": ref(to, tf),
            "timeGrains": ["Day", "Week", "Month", "Quarter", "Year"],
            "additionalDimensions": dim_refs,
            "insightsSettings": {
                "identifyingDimension": {"identifierDimensionReference": dim_refs[0]},
                "insightsDimensionsReferences": dim_refs,
                "insightTypes": [{"type": t, "enabled": True} for t in
                                 ("TopContributors", "BottomContributors", "TopDrivers", "TopDetractors",
                                  "CurrentTrend", "TrendChangeAlert")],
                "singularNoun": "", "pluralNoun": "", "sentiment": sentiment},
            "filters": [], "isCumulative": False, "isGoalEditingBlocked": False}


def existing(api):
    """Return a set of (step, path, apiName) already present, so re-runs skip them."""
    have = set()
    st, m = api.sem("GET", MODEL)
    if st != 200:
        return have
    have.add(("model", "", MODEL))
    for o in m.get("semanticDataObjects", []):
        have.add(("objects", f"{MODEL}/data-objects", o["apiName"]))
        for kind, key in ((D, "semanticDimensions"), (M, "semanticMeasurements")):
            for f in o.get(key, []):
                have.add(("fields", f"{MODEL}/data-objects/{o['apiName']}/{kind}", f["apiName"]))
    for r in m.get("semanticRelationships", []):
        have.add(("relationships", f"{MODEL}/relationships", r["apiName"]))
    for sub, step in (("calculated-measurements", "calcs"), ("calculated-dimensions", "calcs"), ("metrics", "metrics")):
        _, body = api.sem("GET", f"{MODEL}/{sub}")
        for item in (body or {}).get("items", []) + (body or {}).get("metrics", []):
            have.add((step, f"{MODEL}/{sub}", item.get("apiName")))
    return have


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--org")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--only", choices=["model", "objects", "fields", "relationships", "calcs", "metrics"])
    a = ap.parse_args()
    api = None
    have = set()
    if a.apply:
        if not a.org:
            sys.exit("--apply needs -o ALIAS")
        from sdm_rest import Api
        api = Api(a.org, "v66.0")
        have = existing(api)
    for step, method, path, body in payloads():
        if a.only and step != a.only:
            continue
        key = (step, path, body["apiName"])
        if key in have:
            print(f"skip   {step:13} {body['apiName']}")
            continue
        if not a.apply:
            print(f"--- {method} ssot/semantic/models/{path}\n{json.dumps(body, indent=2)}")
            continue
        st, resp = api.sem(method, path, body)
        print(f"{st}    {step:13} {body['apiName']}" + ("" if st < 300 else f"  {json.dumps(resp)[:300]}"))
        if st >= 300 and step in ("model", "objects"):
            sys.exit("stopping: later steps depend on this one")


if __name__ == "__main__":
    main()

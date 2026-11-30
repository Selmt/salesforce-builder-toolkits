"""Data 360 BYOC decision-facts entrypoint — SKELETON.

Materializes ONE row per decision-universe member with explicit zeros so a
downstream decision engine reads `count = 0` instead of "row not found".

Read the runbook before editing. The three things that fail on-platform but pass
local tests:
  1. Do NOT call spark.conf.set(...) on server-controlled props (timeZone etc.).
     The managed runtime is already UTC and rejects the write (PERMISSION_DENIED).
  2. Bundled files/ are not reliably staged. Rules are EMBEDDED below and the
     JSON is only a fallback / editable source of truth. Unit-test they match.
  3. Scrub payload/__pycache__ before zipping.
No Python UDFs — Spark-native expressions only.
"""

import json

from pyspark.sql import DataFrame, functions as F
from datacustomcode.client import Client

# --- config -----------------------------------------------------------------
UNIVERSE = "<UniverseLink__dlm>"          # decision universe (Unified Link)
UNIFIED_ID = "UnifiedRecordId__c"          # universe key column
OUTPUT = "<Output__dlm>"                    # transform-provisioned output DMO

# Embedded copy of files/decision_rules.json (the runtime may not stage the file).
# Keep in sync with the JSON — test_entrypoint asserts they match.
EMBEDDED_RULES = {
    "prefix_len": 8,
    "categories": {
        "<CatA>": {"skus": ["<sku1>", "<sku2>"], "email": "<EMAIL_NAME_A>"}
    },
    "windows": {"browse_days": [2, 1], "purchase_days": [2], "cart_days": [2]},
}


def load_rules(client: Client) -> dict:
    """External JSON for local dev; embedded constant on-platform."""
    try:
        with open(client.find_file_path("decision_rules.json")) as fh:
            return json.load(fh)
    except Exception:  # FileNotFoundError on-platform, and anything else
        return EMBEDDED_RULES


def _prefix_len(rules: dict) -> int:
    """Derive prefix length from the configured SKUs and assert it is uniform,
    so a wrong-length prefix fails loudly instead of silently mis-matching."""
    lens = {len(s) for c in rules["categories"].values() for s in c["skus"]}
    assert len(lens) == 1, f"non-uniform SKU prefix lengths: {lens}"
    return lens.pop()


def _category_expr(col, rules: dict):
    """CASE over category → bucket, using fixed-length prefix equality
    (reproduces LIKE 'prefix%')."""
    n = _prefix_len(rules)
    key = F.substring(col, 1, n)
    expr = F
    branches = None
    for cat, spec in rules["categories"].items():
        cond = key.isin(spec["skus"])
        branches = F.when(cond, F.lit(cat)) if branches is None else branches.when(cond, F.lit(cat))
    return branches  # else NULL


def _branch_counts(df: DataFrame, cat_col, count_alias: str) -> DataFrame:
    """Aggregate one fact source to (uid, category) grain BEFORE combining."""
    return (
        df.filter(cat_col.isNotNull())
        .groupBy(UNIFIED_ID, cat_col.alias("category"))
        .agg(F.count(F.lit(1)).alias(count_alias))
    )


def build(client: Client, rules: dict) -> DataFrame:
    # 1. universe = left side of every join (guarantees a row for everyone)
    universe = client.read_dmo(UNIVERSE).select(F.col(UNIFIED_ID)).distinct()

    # 2. per-source aggregates to profile grain — filter + select FIRST
    #    browse = _branch_counts(...); purchase = ...; cart = ...; email = ...

    # 3. pivot each branch to wide category columns, left-join onto universe
    #    facts = universe
    #    for branch in (browse, purchase, cart, email):
    #        wide = branch.groupBy(UNIFIED_ID).pivot("category").agg(F.first(...))
    #        facts = facts.join(wide, UNIFIED_ID, "left")

    # 4. fill zeros AFTER the joins; add ids + timestamp
    facts = universe  # <-- replace with the joined frame
    facts = facts.fillna(0)
    facts = (
        facts.withColumn("UnifiedIndividualId__c", F.col(UNIFIED_ID))
        .withColumn("DecisionFactId__c", F.col(UNIFIED_ID))  # PK key-qualifier twin
        .withColumn("GeneratedAt__c", F.current_timestamp())
        .drop(UNIFIED_ID)
    )

    # 5. one row per PK
    assert facts.groupBy("UnifiedIndividualId__c").count().filter("count > 1").limit(1).count() == 0
    return facts


def main():
    client = Client()
    rules = load_rules(client)
    out = build(client, rules)
    client.write_dmo(out, OUTPUT, write_mode="OVERWRITE")


if __name__ == "__main__":
    main()

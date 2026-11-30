#!/usr/bin/env python3
"""Run questions through hybrid_search on Product_Documents and show what comes back.

Usage:
    python3 scripts/retrieval_probe.py <org> "<question>" [...]
    python3 scripts/retrieval_probe.py <org> --file questions.txt --k 10
    python3 scripts/retrieval_probe.py <org> --index <Index_Developer_Name> --prefilter "DocumentType__c = 'SmPC'" "..."
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))
from d360_client import D360  # noqa: E402

def sql_literal(text):
    return "'" + text.replace("'", "''") + "'"


def probe(client, question, k, mode, index, prefilter=""):
    sql = (
        f"SELECT v.{mode}_score__c AS score, c.SourceRecordId__c AS file, "
        f"c.Citations__c AS citation, substr(c.Chunk__c, 1, 220) AS snippet "
        f"FROM {mode}_search(TABLE({index}_index__dlm), {sql_literal(question)}, {sql_literal(prefilter)}, {k}) v "
        f"JOIN {index}_chunk__dlm c ON v.RecordId__c = c.RecordId__c "
        f"ORDER BY score DESC"
    )
    result = client.query_sql(sql)
    if "_error" in result:
        return {"question": question, "error": result.get("_detail", "")[:400]}
    rows = [dict(zip([m["name"] for m in result["metadata"]], row)) for row in result.get("data", [])]
    return {"question": question, "mode": mode, "hits": rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("org")
    parser.add_argument("questions", nargs="*")
    parser.add_argument("--file")
    parser.add_argument("--k", type=int, default=10)
    parser.add_argument("--mode", choices=("hybrid", "vector"), default="hybrid")
    parser.add_argument("--index", default="Product_Documents", help="search index developer name")
    parser.add_argument("--prefilter", default="", help="prefilter expression, e.g. DocumentType__c = 'SmPC'")
    args = parser.parse_args()

    questions = list(args.questions)
    if args.file:
        with open(args.file, encoding="utf-8") as handle:
            questions += [line.strip() for line in handle if line.strip()]
    if not questions:
        parser.error("give at least one question")

    client = D360(args.org)
    for question in questions:
        print(json.dumps(probe(client, question, args.k, args.mode, args.index, args.prefilter), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    raise SystemExit(main())

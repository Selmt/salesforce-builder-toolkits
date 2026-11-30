#!/usr/bin/env python3
"""Identity resolution helper: one short line per question instead of the full ruleset JSON.

Uses the sf CLI session (`sf api request rest`), so no External Client App is needed.
Read-only except where noted; it never runs or changes a ruleset itself.

  ir_tool.py status <org> [<ruleset id or label>]       status, last job, profile counts, filter
  ir_tool.py wait   <org> <ruleset> --after <ISO time>  poll until lastJobCompleted is later than --after
  ir_tool.py links  <org> [--link-dmo IndividualIdentityLink__dlm]
                                                        link rows and unified ids per source (cache-busted SQL)
  ir_tool.py body   <org> <ruleset> [--filter FIELD OP VALUE] [--no-filter]
                                                        full update payload for the MCP tool d360_ir_update
                                                        (the update refuses partial bodies); keeps the current
                                                        filter unless --filter or --no-filter is given

Filter values are written without quotes (`EQUALS PT`); see runbook/identity-resolution.md section 3.
"""
import argparse
import datetime as dt
import json
import subprocess
import sys
import time

# Ruleset filters are only returned from v67.0 on; a v66.0 read shows none.
API = "v67.0"


def rest(org, path, method="GET", body=None):
    cmd = ["sf", "api", "request", "rest", f"/services/data/{API}/ssot/{path}", "-o", org, "--method", method]
    if body is not None:
        cmd += ["--body", json.dumps(body)]
    out = subprocess.run(cmd, capture_output=True, text=True)
    text = out.stdout.strip()
    try:
        data = json.loads(text)
    except ValueError:
        sys.exit(f"{method} {path}: no JSON answer ({(out.stderr or text)[:300]})")
    if isinstance(data, list) and data and isinstance(data[0], dict) and data[0].get("errorCode"):
        sys.exit(f"{method} {path}: {data[0].get('errorCode')} {data[0].get('message')}")
    return data


def rulesets(org):
    return rest(org, "identity-resolutions").get("identityResolutions", [])


def find(org, key):
    rows = rulesets(org)
    hits = [r for r in rows if key in (r.get("id"), r.get("label"), r.get("rulesetId"))]
    if len(hits) != 1:
        names = ", ".join(f"{r.get('label')} ({r.get('id')})" for r in rows)
        sys.exit(f"ruleset '{key}' not found uniquely; rulesets: {names}")
    return hits[0]


def filter_text(r):
    parts = []
    for f in r.get("filters") or []:
        for group in f.get("filterCriteria") or []:
            conds = [f"{d.get('fieldName')} {d.get('filterOperator')} {d.get('value')}"
                     for d in group.get("filterDefinitions") or []]
            parts.append(" AND ".join(conds))
    return " OR ".join(parts) if parts else "none"


def line(r):
    return (f"{r.get('label')} [{r.get('id')}] {r.get('rulesetStatus')} | last job {r.get('lastJobStatus')} "
            f"{r.get('lastJobCompleted')} | source {r.get('sourceProfiles')} matched {r.get('matchedSourceProfiles')} "
            f"unified {r.get('totalUnifiedProfiles')} | auto {r.get('doesRunAutomatically')} | filter {filter_text(r)}")


def cmd_status(a):
    rows = [find(a.org, a.ruleset)] if a.ruleset else rulesets(a.org)
    for r in rows:
        print(line(r))


def cmd_wait(a):
    after = a.after
    deadline = time.time() + a.timeout
    while True:
        r = find(a.org, a.ruleset)
        done = r.get("lastJobCompleted") or ""
        if done > after:
            print(line(r))
            if r.get("lastJobStatus") == "SUCCESS" and not r.get("totalUnifiedProfiles"):
                print("WARNING: run succeeded with 0 unified profiles; the filter probably excluded every row")
            return
        if time.time() > deadline:
            sys.exit(f"timeout; still {line(r)}")
        time.sleep(a.every)


def cmd_links(a):
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M%S")
    sql = (f"SELECT ssot__DataSourceObjectId__c AS src_{stamp}, COUNT(*) AS links, "
           f"COUNT(DISTINCT UnifiedRecordId__c) AS unified FROM {a.link_dmo} GROUP BY 1")
    res = rest(a.org, "query-sql", "POST", {"sql": sql})
    rows = res.get("data") or []
    if not rows:
        print(f"{a.link_dmo}: 0 links")
    for row in rows:
        print(f"{row[0]}: {row[1]} links, {row[2]} unified ids")


def write_body(r, flt):
    rules = [{"label": m.get("label"),
              "criteria": {"criteria": [{k: c[k] for k in ("caseSensitiveMatch", "entityName", "fieldName",
                                                         "matchMethodType", "shouldMatchOnBlank") if k in c}
                                        for c in m.get("criteria") or []]}}
             for m in r.get("matchRules") or []]
    rec = [{"entityName": x.get("entityName"), "ruleType": x.get("ruleType"),
            "shouldIgnoreEmptyValue": x.get("shouldIgnoreEmptyValue"),
            "sources": {"sources": [{"name": s.get("name")} for s in x.get("sources") or []]}}
           for x in r.get("reconciliationRules") or []]
    body = {"label": r.get("label"), "doesRunAutomatically": r.get("doesRunAutomatically"),
            "matchRules": {"rules": rules}, "reconciliationRules": {"rules": rec}}
    if flt is not None:
        body["filters"] = flt
    return {"identityResolution": r.get("id"), "input": body}


def cmd_body(a):
    r = find(a.org, a.ruleset)
    if a.no_filter:
        flt = {"filters": []}
    elif a.filter:
        field, op, value = a.filter
        entity = r.get("secondaryDmo") or "ssot__Individual__dlm"
        flt = {"filters": [{"entityName": entity, "filterCriteria": {"filterCriteria": [{"filterDefinitions": {
            "filterDefinitions": [{"fieldName": field, "filterOperator": op, "value": value.strip("'\""),
                                   "caseSensitiveFilter": False, "shouldTrim": True}]}}]}}]}
    else:
        flt = {"filters": [{"entityName": f.get("entityName"), "filterCriteria": {"filterCriteria": [
            {"filterDefinitions": {"filterDefinitions": g.get("filterDefinitions") or []}}
            for g in f.get("filterCriteria") or []]}} for f in r.get("filters") or []]}
    print(json.dumps(write_body(r, flt)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("status"); s.add_argument("org"); s.add_argument("ruleset", nargs="?"); s.set_defaults(fn=cmd_status)
    w = sub.add_parser("wait"); w.add_argument("org"); w.add_argument("ruleset")
    w.add_argument("--after", required=True, help="ISO time; wait for a job completed after it")
    w.add_argument("--every", type=int, default=60); w.add_argument("--timeout", type=int, default=3600)
    w.set_defaults(fn=cmd_wait)
    l = sub.add_parser("links"); l.add_argument("org"); l.add_argument("--link-dmo", default="IndividualIdentityLink__dlm")
    l.set_defaults(fn=cmd_links)
    b = sub.add_parser("body"); b.add_argument("org"); b.add_argument("ruleset")
    b.add_argument("--filter", nargs=3, metavar=("FIELD", "OP", "VALUE")); b.add_argument("--no-filter", action="store_true")
    b.set_defaults(fn=cmd_body)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()

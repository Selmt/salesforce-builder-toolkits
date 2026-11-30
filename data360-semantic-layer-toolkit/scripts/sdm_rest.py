#!/usr/bin/env python3
"""Helper for the Data 360 semantic layer Connect REST API, using the sf CLI session of an org alias.

    python sdm_rest.py -o ALIAS export Sales_SDM                       # model + calc fields + metrics -> backups/
    python sdm_rest.py -o ALIAS get    Sales_SDM/metrics/Net_Sales_mtc
    python sdm_rest.py -o ALIAS post   Sales_SDM/calculated-measurements body.json
    python sdm_rest.py -o ALIAS merge-put Sales_SDM/metrics/Net_Sales_mtc '{"description": "..."}'
    python sdm_rest.py -o ALIAS patch-model Sales_SDM '{"agentEnabled": true}'
    python sdm_rest.py -o ALIAS validate Sales_SDM
    python sdm_rest.py -o ALIAS query query.json                       # POST /semantic-engine/gateway
    python sdm_rest.py desc-check "Some description"                   # length after double HTML-encoding

merge-put is the safe update for every sub-resource that rejects PATCH (metrics, data objects, base fields,
relationships): GET the full body, overlay the given keys, strip read-only fields, PUT the whole body, and GET
again to show what survived. Paths are relative to /services/data/<version>/ssot/semantic/models/.
"""
import argparse
import datetime
import html
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

READ_ONLY = {"id", "createdBy", "createdDate", "lastModifiedBy", "lastModifiedDate", "url",
             "semanticDimensionsUrl", "semanticMeasurementsUrl"}


def org_session(alias):
    def sf(*args):
        r = subprocess.run(["sf", *args, "--json"], capture_output=True, text=True)
        return json.loads(r.stdout or "{}").get("result", {})
    tok = sf("org", "auth", "show-access-token", "--target-org", alias).get("accessToken")
    disp = sf("org", "display", "--target-org", alias)
    tok = tok or disp.get("accessToken")
    if not (tok and disp.get("instanceUrl")):
        sys.exit(f"could not read a session for org alias '{alias}'")
    return disp["instanceUrl"].rstrip("/"), tok


class Api:
    def __init__(self, alias, version):
        self.inst, self.tok = org_session(alias)
        self.base = f"{self.inst}/services/data/{version}"

    def call(self, method, path, body=None):
        url = path if path.startswith("http") else f"{self.base}/{path.lstrip('/')}"
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self.tok}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                raw = r.read().decode()
                return r.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            raw = e.read().decode()
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, raw

    def sem(self, method, rel, body=None):
        return self.call(method, f"ssot/semantic/models/{rel}", body)


def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in o.items() if k not in READ_ONLY}
    if isinstance(o, list):
        return [strip(v) for v in o]
    return o


def unescape(o):
    if isinstance(o, dict):
        return {k: unescape(v) for k, v in o.items()}
    if isinstance(o, list):
        return [unescape(v) for v in o]
    return html.unescape(o) if isinstance(o, str) else o


def stored_len(text):
    return len(html.escape(html.escape(text, quote=True), quote=True))


def out(status, body):
    print(status)
    print(json.dumps(body, indent=2) if not isinstance(body, str) else body)
    sys.exit(0 if status and status < 300 else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--org")
    ap.add_argument("--version", default="v66.0")
    ap.add_argument("action", choices=["export", "get", "post", "merge-put", "patch-model",
                                       "validate", "query", "desc-check"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()

    if a.action == "desc-check":
        n = stored_len(a.args[0])
        print(f"raw={len(a.args[0])} double-encoded={n} -> {'OK' if n <= 255 else 'TOO LONG for field/metric descriptions'}")
        return
    if not a.org:
        sys.exit("-o ALIAS is required")
    api = Api(a.org, a.version)

    if a.action == "export":
        (model,) = a.args
        folder = f"backups/{model}_{datetime.datetime.now():%Y%m%dT%H%M%S}"
        os.makedirs(folder, exist_ok=True)
        for name, rel in [("model", model), ("calculated_dimensions", f"{model}/calculated-dimensions"),
                          ("calculated_measurements", f"{model}/calculated-measurements"),
                          ("metrics", f"{model}/metrics"), ("logical_views", f"{model}/logical-views")]:
            st, body = api.sem("GET", rel)
            with open(f"{folder}/{name}.json", "w") as f:
                json.dump(body, f, indent=2)
            print(f"{st} {folder}/{name}.json")
        return
    if a.action == "get":
        out(*api.sem("GET", a.args[0]))
    if a.action == "post":
        out(*api.sem("POST", a.args[0], json.load(open(a.args[1]))))
    if a.action == "patch-model":
        out(*api.sem("PATCH", a.args[0], json.loads(a.args[1])))
    if a.action == "validate":
        st, body = api.sem("POST", f"{a.args[0]}/validate", {})
        if st == 405:
            st, body = api.sem("GET", f"{a.args[0]}/validate")
        out(st, body)
    if a.action == "query":
        out(*api.call("POST", "semantic-engine/gateway", json.load(open(a.args[0]))))
    if a.action == "merge-put":
        rel, overlay = a.args[0], json.loads(a.args[1])
        st, current = api.sem("GET", rel)
        if st != 200:
            out(st, current)
        os.makedirs("backups", exist_ok=True)
        bk = f"backups/{rel.replace('/', '_')}_{datetime.datetime.now():%Y%m%dT%H%M%S}.json"
        with open(bk, "w") as f:
            json.dump(current, f, indent=2)
        print(f"backup: {bk}", file=sys.stderr)
        desc = overlay.get("description")
        if desc and stored_len(desc) > 255 and "/" in rel:
            sys.exit(f"description is {stored_len(desc)} characters after double HTML-encoding (limit 255)")
        # GET returns expressions, labels and descriptions HTML-escaped; PUT expects them raw
        body = unescape(strip(current))
        body.update(overlay)
        st, resp = api.sem("PUT", rel, body)
        if st >= 300:
            out(st, resp)
        _, after = api.sem("GET", rel)
        for key in ("additionalDimensions", "insightsSettings", "criteria", "semanticDimensions"):
            if isinstance(current, dict) and key in current:
                before_n = len(current[key]) if isinstance(current[key], list) else 1
                after_v = (after or {}).get(key)
                after_n = len(after_v) if isinstance(after_v, list) else (1 if after_v else 0)
                print(f"{key}: before={before_n} after={after_n}")
        out(st, resp)


if __name__ == "__main__":
    main()

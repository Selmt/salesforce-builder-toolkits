#!/usr/bin/env python3
"""Small helper for the Tableau Next REST API (dashboards and visualizations).

Uses the sf CLI session of an org alias. Every write first saves the current body to
./backups/ so it can be restored with `put-body`.

    python tn_rest.py -o ALIAS get dashboards Sales_Overview            > dash.json
    python tn_rest.py -o ALIAS strip dashboards dash.json               > patch.json
    python tn_rest.py -o ALIAS patch dashboards Sales_Overview patch.json
    python tn_rest.py -o ALIAS post dashboards new_dashboard.json
    python tn_rest.py -o ALIAS bundle Sales_Overview                    # diagnose blank widgets
    python tn_rest.py -o ALIAS delete visualizations Old_Viz

Defaults: API path version v68.0 (env TN_API_VERSION, or --version) with minorVersion=10
(--minor). Use the API version a visualization was saved at, or newer: in October 2026
visualization GETs returned 422 DOWNGRADE_VERSION_ERROR on v64.0 to v67.0 and 200 on v68.0.
The body shape (and minorVersion=10) was verified at v67.0 only; on v68.0, GET an existing
visualization first and compare its shape before POSTing generated bodies.
Read-only fields are stripped with the lists in strip_dashboard() / strip_visualization().
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

DASH_TOP_READONLY = ["createdBy", "createdDate", "lastModifiedBy", "lastModifiedDate",
                     "id", "url", "permissions", "customViews"]
VIZ_TOP_READONLY = ["createdBy", "createdDate", "lastModifiedBy", "lastModifiedDate",
                    "id", "url", "permissions", "sourceVersion", "workspaceIdOrApiName"]


def org_session(alias):
    def sf(*args):
        r = subprocess.run(["sf", *args, "--json"], capture_output=True, text=True)
        return json.loads(r.stdout or "{}").get("result", {})
    tok = sf("org", "auth", "show-access-token", "--target-org", alias).get("accessToken")
    disp = sf("org", "display", "--target-org", alias)
    tok = tok or disp.get("accessToken")
    inst = disp.get("instanceUrl")
    if not (tok and inst):
        sys.exit(f"could not read a session for org alias '{alias}' (run sf org login web)")
    return inst.rstrip("/"), tok


def call(method, url, token, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Authorization": f"Bearer {token}",
                                          "Content-Type": "application/json"})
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


def strip_dashboard(d):
    for k in DASH_TOP_READONLY:
        d.pop(k, None)
    if d.get("widgets") is None:
        d["widgets"] = {}  # a null widgets map crashes the server
    for w in d["widgets"].values():
        src = w.get("source")
        if isinstance(src, dict):
            src.pop("label", None)
            src.pop("type", None)
    return d


def strip_visualization(v):
    for k in VIZ_TOP_READONLY:
        v.pop(k, None)
    for k in ("id", "url"):
        (v.get("dataSource") or {}).pop(k, None)
    for f in (v.get("fields") or {}).values():
        f.pop("id", None)
    for k in ("id", "url", "isOriginal"):
        (v.get("view") or {}).pop(k, None)
    return v


def backup(kind, name, body):
    os.makedirs("backups", exist_ok=True)
    path = f"backups/{kind}_{name}_{datetime.datetime.now():%Y%m%d_%H%M%S}.json"
    with open(path, "w") as f:
        json.dump(body, f, indent=2)
    print(f"backup: {path}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--org", required=True)
    ap.add_argument("--version", default=os.environ.get("TN_API_VERSION", "v68.0"),
                    help="API path version (default: $TN_API_VERSION or v68.0)")
    ap.add_argument("--minor", default="10", help="minorVersion query value; '' to omit")
    ap.add_argument("action", choices=["get", "strip", "patch", "post", "delete", "bundle"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    inst, tok = org_session(a.org)
    q = f"?minorVersion={a.minor}" if a.minor else ""
    base = f"{inst}/services/data/{a.version}/tableau"

    def url(kind, name=""):
        return f"{base}/{kind}" + (f"/{name}" if name else "") + q

    if a.action == "get":
        kind, name = a.args
        st, body = call("GET", url(kind, name), tok)
        print(json.dumps(body, indent=2))
        sys.exit(0 if st == 200 else 1)
    if a.action == "strip":
        kind, path = a.args
        body = json.load(open(path))
        body = strip_dashboard(body) if kind == "dashboards" else strip_visualization(body)
        print(json.dumps(body, indent=2))
        return
    if a.action in ("patch", "delete"):
        kind, name = a.args[0], a.args[1]
        st, current = call("GET", url(kind, name), tok)
        if st == 200:
            backup(kind, name, current)
        if a.action == "delete":
            st, body = call("DELETE", url(kind, name), tok)
        else:
            st, body = call("PATCH", url(kind, name), tok, json.load(open(a.args[2])))
        print(st, json.dumps(body, indent=2) if body else "")
        sys.exit(0 if st < 300 else 1)
    if a.action == "post":
        kind, path = a.args
        st, body = call("POST", url(kind), tok, json.load(open(path)))
        print(st, json.dumps(body, indent=2))
        sys.exit(0 if st < 300 else 1)
    if a.action == "bundle":
        (name,) = a.args
        st, body = call("GET", f"{base}/dashboards/{name}/bundle{q}", tok)
        if st != 200:
            print(st, body)
            sys.exit(1)
        print("cached:", body.get("cached"))
        # Nov 2026: widgets sit under body["dashboard"]; per-asset status under body["bundledAssets"]
        widgets = body.get("widgets") or (body.get("dashboard") or {}).get("widgets")
        if isinstance(widgets, dict):
            widgets = [dict(w, name=n) for n, w in widgets.items()]
        if not widgets:
            print("no widgets key; top-level keys:", list(body.keys()))
        for w in widgets or []:
            print(f"  {w.get('name')}: status={w.get('status')} source={json.dumps(w.get('source'))}")
        for aid, a_ in (body.get("bundledAssets") or {}).items():
            print(f"  asset {aid}: type={a_.get('type')} status={a_.get('status')}")


if __name__ == "__main__":
    main()

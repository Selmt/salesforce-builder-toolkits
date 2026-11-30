#!/usr/bin/env python3
"""Export Tableau Next dashboards and visualizations from an org and print a compact layout summary (read-only).

Use it to study a reference dashboard (grid, sections, card setup, chart types) or to find how existing charts
express filters and sorts, without reading raw JSON. Full bodies go to --out; the terminal gets one line per widget.

    python3 tn_inventory.py --workspace Marketing_Performance_Intelligence --org my-alias --out ref/mpi
    python3 tn_inventory.py --dashboard My_Dashboard [--styles]        # one dashboard, with widget styles
    python3 tn_inventory.py --scan-filters --org my-alias              # distinct filter / sort shapes in the org

--org defaults to `target-org` in .sf/config.json. API v68.0 (Tableau Next REST).
"""
import argparse, json, os, subprocess, sys
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor

VERSION = "v68.0"


def default_org():
    try:
        return json.load(open(os.path.join(os.getcwd(), ".sf", "config.json")))["target-org"]
    except (OSError, KeyError, ValueError):
        return None


def api(org, path):
    out = subprocess.run(["sf", "api", "request", "rest", "-o", org, f"/services/data/{VERSION}/tableau/{path}"],
                         capture_output=True, text=True).stdout
    starts = [i for i in (out.find("{"), out.find("[")) if i >= 0]
    try:
        return json.loads(out[min(starts):]) if starts else {}
    except ValueError:
        return {}


def text_of(w):
    return "".join(c.get("insert", "") for c in w["parameters"].get("content", [])).strip().replace("\n", " / ")


def summarize(name, d, V, styles=False):
    L, W = d["layouts"][0], d["widgets"]
    print(f"===== {name} | {d.get('label')} | cols {L.get('columnCount')} rowH {L.get('rowHeight')} "
          f"maxW {L.get('maxWidth')} style {json.dumps(L.get('style'))}")
    for p in L["pages"]:
        print(f"  page {p.get('label')}")
        for w in sorted(p["widgets"], key=lambda w: (w["row"], w["column"])):
            wd = W[w["name"]]
            t, par = wd["type"], wd.get("parameters", {})
            pos = f"r{w['row']:>3} c{w['column']:>3} {w['colspan']:>3}x{w['rowspan']:<3}"
            if t == "visualization":
                src = wd.get("source", {}).get("name")
                vs = V.get(src, {}).get("visualSpecification", {})
                info = f"{src} | {vs.get('layout')} {vs.get('marks', {}).get('panes', {}).get('type')} | {V.get(src, {}).get('label')}"
            elif t == "text":
                info = f"'{text_of(wd)[:80]}'"
            elif t == "metric":
                info = f"{wd.get('source', {}).get('name')} {json.dumps(par.get('metricOption', {}).get('layout', {}).get('componentVisibility'))}"
            elif t == "filter":
                info = json.dumps(par.get("filterOption"))
            elif t == "button":
                info = f"'{par.get('text')}'"
            else:
                info = ""
            if t == "text" and not info.strip("'"):
                info = "(spacer)"
            st = f" style {json.dumps(par.get('widgetStyle'))}" if styles and par.get("widgetStyle") else ""
            print(f"    {pos} {t:13} {info}{st}")


def scan_filters(org, names, workers):
    with ThreadPoolExecutor(workers) as ex:
        bodies = list(ex.map(lambda n: api(org, f"visualizations/{n}"), names))
    seen = OrderedDict()
    for v in bodies:
        vw = v.get("view", {}).get("viewSpecification", {}) if isinstance(v, dict) else {}
        for bucket in ("filter", "aggregateFilter", "contextFilter"):
            for f in (vw.get(bucket) or {}).get("filters", []):
                fi = f.get("filter", {})
                key = (bucket, fi.get("operator"), tuple(sorted(f)), tuple(sorted(fi)))
                seen.setdefault(key, (v.get("name"), json.dumps(f)[:300]))
        for s in (vw.get("sortOrders") or {}).get("fields", {}).values():
            seen.setdefault(("sort", s.get("type")), (v.get("name"), json.dumps(s)[:200]))
        fit = (v.get("visualSpecification", {}).get("layout"), v.get("visualSpecification", {}).get("style", {}).get("fit"))
        seen.setdefault(("fit",) + fit, (v.get("name"), ""))
    for k, (n, ex) in seen.items():
        print(k, n, ex)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--org", default=default_org())
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--workspace")
    g.add_argument("--dashboard", nargs="+")
    g.add_argument("--scan-filters", action="store_true")
    ap.add_argument("--out", help="folder for dashboards.json and visualizations.json")
    ap.add_argument("--styles", action="store_true", help="also print each widget's widgetStyle")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    if not a.org:
        sys.exit("no --org and no target-org in .sf/config.json")
    if a.scan_filters:
        names = [v["name"] for v in api(a.org, "visualizations?pageSize=200").get("visualizations", [])]
        print(f"{len(names)} visualizations")
        scan_filters(a.org, names, a.workers)
        return
    if a.workspace:
        assets = api(a.org, f"workspaces/{a.workspace}/assets?pageSize=200")
        items = assets.get("workspaceAssets") or assets.get("assets") or []
        dashboards = [i["name"] for i in items if i.get("assetType") == "AnalyticsDashboard"]
    else:
        dashboards = a.dashboard
    with ThreadPoolExecutor(a.workers) as ex:
        D = dict(zip(dashboards, ex.map(lambda n: api(a.org, f"dashboards/{n}"), dashboards)))
        viz = sorted({w["source"]["name"] for d in D.values() for w in d.get("widgets", {}).values()
                      if w.get("type") == "visualization" and w.get("source", {}).get("name")})
        V = dict(zip(viz, ex.map(lambda n: api(a.org, f"visualizations/{n}"), viz)))
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        json.dump(D, open(os.path.join(a.out, "dashboards.json"), "w"), indent=1)
        json.dump(V, open(os.path.join(a.out, "visualizations.json"), "w"), indent=1)
        print(f"saved {len(D)} dashboards, {len(V)} visualizations to {a.out}")
    for n, d in D.items():
        if d.get("layouts"):
            summarize(n, d, V, a.styles)
        else:
            print(f"===== {n}: not readable ({json.dumps(d)[:200]})")


if __name__ == "__main__":
    main()

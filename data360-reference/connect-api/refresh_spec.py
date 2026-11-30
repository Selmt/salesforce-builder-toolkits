#!/usr/bin/env python3
"""Refresh the Data 360 Connect REST API OpenAPI spec from developer.salesforce.com.

    python3 refresh_spec.py           # download, compare, update spec + ENDPOINTS.md + spec-meta.json
    python3 refresh_spec.py --index   # only rebuild ENDPOINTS.md from the local spec

The spec URL answers 404 to curl and Python HTTP clients, and a Playwright page navigation returns the
text re-encoded (’ becomes â€™). Fetching it with the browser's fetch() from a developer.salesforce.com
page returns the original bytes, so that's what this script does. Needs: pip install playwright pyyaml;
playwright install chromium.
"""
import base64
import datetime
import hashlib
import json
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC_URL = "https://developer.salesforce.com/static/datacloud/connectapi/spec/cdp-connect-api-Swagger.yaml"
DOCS_PAGE = "https://developer.salesforce.com/docs/data/connectapi/references/spec"
SPEC = os.path.join(HERE, "cdp-connect-api-Swagger.yaml")
META = os.path.join(HERE, "spec-meta.json")
INDEX = os.path.join(HERE, "ENDPOINTS.md")
METHODS = ("get", "post", "put", "patch", "delete")


def download():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(DOCS_PAGE, wait_until="domcontentloaded")
        res = page.evaluate("""async (u) => {
            const r = await fetch(u);
            const buf = new Uint8Array(await r.arrayBuffer());
            let s = '';
            for (let i = 0; i < buf.length; i += 32768) s += String.fromCharCode.apply(null, buf.subarray(i, i + 32768));
            return {status: r.status, b64: btoa(s), lastModified: r.headers.get('last-modified')};
        }""", SPEC_URL)
        browser.close()
    if res["status"] != 200:
        sys.exit(f"Download failed: HTTP {res['status']}")
    data = base64.b64decode(res["b64"])
    if not data.startswith(b"openapi:"):
        sys.exit("Download didn't return an OpenAPI document.")
    return data, res["lastModified"]


def operations(spec):
    ops = {}
    for path, item in (spec.get("paths") or {}).items():
        for method, op in item.items():
            if method in METHODS and isinstance(op, dict):
                ops[f"{method.upper()} {path}"] = {
                    "summary": op.get("summary") or "",
                    "tag": (op.get("tags") or ["Other"])[0],
                    "deprecated": bool(op.get("deprecated")),
                }
    return ops


def write_index(spec, meta):
    ops = operations(spec)
    by_tag = {}
    for key, op in ops.items():
        by_tag.setdefault(op["tag"], []).append((key, op))
    lines = [
        "# Data 360 Connect REST API — endpoint index",
        "",
        f"Generated from `cdp-connect-api-Swagger.yaml` (API version {spec['info'].get('version')}, "
        f"published {meta.get('lastModified') or 'unknown'}, fetched {meta.get('fetchedAt')}). "
        f"{len(ops)} operations in {len(by_tag)} groups. Paths are relative to `/services/data/v{{version}}`.",
        "",
        "Refresh with `python3 refresh_spec.py`. For request and response bodies, look up the operation in the YAML.",
        "",
    ]
    for tag in sorted(by_tag):
        lines += [f"## {tag}", "", "| Method | Path | Summary |", "|---|---|---|"]
        for key, op in sorted(by_tag[tag], key=lambda x: (x[0].split(" ", 1)[1], x[0])):
            method, path = key.split(" ", 1)
            summary = op["summary"].replace("|", "\\|") + (" *(deprecated)*" if op["deprecated"] else "")
            lines.append(f"| {method} | `{path}` | {summary} |")
        lines.append("")
    with open(INDEX, "w") as f:
        f.write("\n".join(lines))


def main():
    if "--index" in sys.argv:
        spec = yaml.safe_load(open(SPEC))
        write_index(spec, json.load(open(META)) if os.path.exists(META) else {})
        print(f"Rebuilt {INDEX}")
        return

    old_spec = yaml.safe_load(open(SPEC)) if os.path.exists(SPEC) else None
    old_meta = json.load(open(META)) if os.path.exists(META) else {}
    data, last_modified = download()
    sha = hashlib.sha256(data).hexdigest()
    new_spec = yaml.safe_load(data)
    meta = {
        "source": SPEC_URL,
        "apiVersion": new_spec["info"].get("version"),
        "lastModified": last_modified,
        "sha256": sha,
        "bytes": len(data),
        "fetchedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    if old_meta.get("sha256") == sha:
        print(f"Unchanged: API version {meta['apiVersion']}, published {last_modified}, {len(data):,} bytes.")
        old_meta["fetchedAt"] = meta["fetchedAt"]
        json.dump(old_meta, open(META, "w"), indent=1)
        return

    with open(SPEC, "wb") as f:
        f.write(data)
    json.dump(meta, open(META, "w"), indent=1)
    write_index(new_spec, meta)

    new_ops = operations(new_spec)
    print(f"Updated: API version {old_meta.get('apiVersion', '?')} -> {meta['apiVersion']}, "
          f"published {last_modified}, {len(new_ops)} operations.")
    if old_spec:
        old_ops = operations(old_spec)
        added = sorted(set(new_ops) - set(old_ops))
        removed = sorted(set(old_ops) - set(new_ops))
        newly_deprecated = sorted(k for k in new_ops if k in old_ops and new_ops[k]["deprecated"] and not old_ops[k]["deprecated"])
        for label, items in (("Added", added), ("Removed", removed), ("Newly deprecated", newly_deprecated)):
            print(f"{label}: {len(items)}")
            for k in items[:50]:
                print(f"  {k}  {new_ops.get(k, old_ops.get(k))['summary']}")


if __name__ == "__main__":
    main()

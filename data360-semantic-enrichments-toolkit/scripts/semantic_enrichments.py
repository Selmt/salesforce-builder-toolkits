#!/usr/bin/env python3
"""List, load and delete Data 360 semantic enrichment statements through the page controller of the
Semantic Enrichments (Beta) page.

Why: the Connect API (/ssot/waii/semantic-context) is gated per org (403 FUNCTIONALITY_NOT_ENABLED)
even when the page works. This script logs in with the sf CLI session (no password), opens the page in
headless Chromium and calls the same Aura controller actions the page uses.

    python3 semantic_enrichments.py list   -o <org> [--tag <tag>]
    python3 semantic_enrichments.py export -o <org> [--tag <tag>] --out statements.json
    python3 semantic_enrichments.py load   -o <org> --source statements.json [--dry]
    python3 semantic_enrichments.py delete -o <org> --tag <tag> [--dry]
    python3 semantic_enrichments.py dedupe -o <org> --tag <tag> [--dry]   # keep one copy per statement
    python3 semantic_enrichments.py ask    -o <org> "What were net sales in the UK by month?"

`export` writes the same format `load` reads, so statements can be copied between orgs (sandbox to production).
`ask` calls the synchronous Data Q&A action cdpChatInterface as the logged-in user and prints the generated SQL
and answer, to check that a statement is applied (no browser needed).

statements.json: {"statements": [{"statement", "scope", "always_include", "lookup_summaries",
"labels", "critical"?, "enabled"?}]}  (see templates/statements.template.json)

Controller quirks (verified Oct 2026):
- createOrUpdateStatement with an existing id adds a second statement with the same id; it does not update.
- deleteStatements removes every statement with that id. To change a statement: delete it, then load it again.
- load skips statements whose text already exists, so it is safe to re-run.
Requires: pip install playwright && playwright install chromium; sf CLI logged in to the org.
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.parse

from playwright.sync_api import sync_playwright

PAGE = "/lightning/n/standard-SemanticContext"
CTRL = "serviceComponent://ui.cdp.components.controllers.semanticcontext.SemanticContextController/ACTION$"


class Page:
    def __init__(self, org, playwright):
        out = subprocess.run(["sf", "org", "open", "-o", org, "--url-only", "--json", "-p", PAGE],
                             capture_output=True, text=True)
        url = json.loads(out.stdout)["result"]["url"]
        self.browser = playwright.chromium.launch(headless=True)
        self.page = self.browser.new_page()
        seen = []
        self.page.on("request", lambda r: seen.append((r.url.split("?")[0], r.post_data or ""))
                     if r.method == "POST" and "/aura" in r.url else None)
        self.page.goto(url, wait_until="domcontentloaded", timeout=120000)
        # Playwright's sync API only delivers events inside its own calls, so wait with wait_for_timeout.
        self.page.wait_for_timeout(25000)
        self.ctx = None
        for u, body in seen:
            parts = dict(urllib.parse.parse_qsl(body))
            if parts.get("aura.token") and parts.get("aura.context"):
                self.ctx = (u, parts["aura.context"], parts["aura.token"])
                break
        if not self.ctx:
            raise SystemExit("Could not capture the page session. Is the Semantic Enrichments tab visible to this user?")

    def action(self, name, params):
        url, context, token = self.ctx
        message = json.dumps({"actions": [{"id": "1;a", "descriptor": CTRL + name, "callingDescriptor": "UNKNOWN",
                                           "params": params}]})
        body = urllib.parse.urlencode({"message": message, "aura.context": context, "aura.pageURI": PAGE,
                                       "aura.token": token})
        text = self.page.evaluate("""async ([url, body]) => {
            const r = await fetch(url + '?r=99', {method: 'POST',
              headers: {'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'}, body});
            return await r.text(); }""", [url, body])
        act = json.loads(text[text.find("{"):])["actions"][0]
        if act.get("state") != "SUCCESS":
            raise RuntimeError(f"{name} failed: {json.dumps(act.get('error'))[:500]}")
        return act.get("returnValue")

    def statements(self, tag=None):
        rv = self.action("getSemanticStatements", {"searchText": "", "enabled": None, "labels": [tag] if tag else [],
                                                   "scopes": [], "hasWarning": None, "offset": 0, "limit": 5000,
                                                   "dataSource": "datacloud"})
        rv = json.loads(rv) if isinstance(rv, str) else rv
        items = rv.get("semanticContext") or []
        return [s for s in items if not tag or tag in (s.get("labels") or [])]

    def close(self):
        self.browser.close()


def show(items):
    for s in items:
        print(f"  {s.get('scope')} | always={s.get('alwaysInclude')} | critical={s.get('critical')} | "
              f"keywords={len(s.get('lookupSummaries') or [])} | {s.get('statement', '')[:60]}")
    print(f"{len(items)} statements")


def to_file_format(s):
    return {"statement": s.get("statement"), "always_include": bool(s.get("alwaysInclude")),
            "lookup_summaries": s.get("lookupSummaries") or [], "scope": s.get("scope"),
            "labels": s.get("labels") or [], "critical": bool(s.get("critical")), "enabled": s.get("enabled", True)}


def ask(org, question, api="v67.0"):
    body = "/tmp/semantic_enrichments_ask.json"
    with open(body, "w") as f:
        json.dump({"inputs": [{"userUtterance": question, "dataSpaceName": "default"}]}, f)
    out = subprocess.run(["sf", "api", "request", "rest", "-o", org, "--method", "POST", "--body", "@" + body,
                          f"/services/data/{api}/actions/standard/cdpChatInterface"], capture_output=True, text=True)
    try:
        res = json.loads(out.stdout)
    except ValueError:
        raise SystemExit(out.stdout[:1000] or out.stderr[:1000])
    first = res[0] if isinstance(res, list) and res else res
    if not first.get("isSuccess", True):
        raise SystemExit(json.dumps(first.get("errors"), indent=1))
    outputs = first.get("outputValues") or {}
    for key in ("generatedSql", "sql", "query"):
        if outputs.get(key):
            print("SQL:\n" + str(outputs[key]) + "\n")
            break
    for key in ("response", "answer", "message", "chatResponse"):
        if outputs.get(key):
            print("Answer:\n" + str(outputs[key]))
            break
    else:
        print(json.dumps(outputs, indent=1)[:3000])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["list", "export", "load", "enable", "delete", "dedupe", "ask"])
    ap.add_argument("question", nargs="?")
    ap.add_argument("-o", "--org", required=True)
    ap.add_argument("--tag")
    ap.add_argument("--source")
    ap.add_argument("--out")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.command == "ask":
        if not a.question:
            raise SystemExit('ask needs a question: ask -o <org> "..."')
        return ask(a.org, a.question)
    with sync_playwright() as p:
        pg = Page(a.org, p)
        try:
            if a.command == "list":
                show(pg.statements(a.tag))
            elif a.command == "export":
                if not a.out:
                    raise SystemExit("--out is required for export")
                items = [to_file_format(s) for s in pg.statements(a.tag) if not s.get("isReadOnly")]
                with open(a.out, "w") as f:
                    json.dump({"version": "", "statements": items}, f, indent=2, ensure_ascii=False)
                print(f"exported {len(items)} statements to {a.out}")
            elif a.command == "load":
                if not a.source:
                    raise SystemExit("--source is required for load")
                have = {s.get("statement") for s in pg.statements()}
                made = 0
                for st in json.load(open(a.source))["statements"]:
                    if st["statement"] in have:
                        print(f"  exists, skipped: {st['statement'][:60]}")
                        continue
                    if len(st["statement"]) > 1000:
                        print(f"  too long (>1000 chars), skipped: {st['statement'][:60]}")
                        continue
                    new = {"id": "", "statement": st["statement"], "labels": st.get("labels", []),
                           "scope": st["scope"], "enabled": st.get("enabled", True),
                           "alwaysInclude": bool(st["always_include"]),
                           "critical": bool(st.get("critical", st["always_include"])),
                           "lookupSummaries": [] if st["always_include"] else st.get("lookup_summaries", [])}
                    if not a.dry:
                        started = time.time()
                        try:
                            pg.action("createOrUpdateStatement", {"statement": json.dumps(new), "dataSource": "datacloud"})
                        except RuntimeError as e:
                            # A slow save can fail here and still be stored (several times); check before going on.
                            if st["statement"] not in {s.get("statement") for s in pg.statements()}:
                                raise
                            print(f"  saved despite error ({str(e)[:80]})")
                        print(f"  saved in {time.time() - started:.0f}s: {st['statement'][:60]}")
                    made += 1
                print(f"{'would load' if a.dry else 'loaded'} {made} statements")
            elif a.command == "dedupe":
                if not a.tag:
                    raise SystemExit("--tag is required for dedupe")
                items = [s for s in pg.statements(a.tag) if not s.get("isReadOnly")]
                # Keep one copy per (text, scope), preferring an enabled one; ids are unique per copy.
                keep = {}
                for s in sorted(items, key=lambda s: not s.get("enabled")):
                    keep.setdefault((s["statement"], s["scope"]), s["id"])
                dups = [s for s in items if keep[(s["statement"], s["scope"])] != s["id"]]
                show(dups)
                if not a.dry and dups:
                    pg.action("deleteStatements", {"ids": [s["id"] for s in dups], "dataSource": "datacloud"})
                print(f"{'would delete' if a.dry else 'deleted'} {len(dups)} duplicates tagged {a.tag}, "
                      f"keeping {len(keep)}")
            elif a.command == "enable":
                if not a.tag:
                    raise SystemExit("--tag is required for enable")
                off = [s for s in pg.statements(a.tag) if not s.get("isReadOnly") and not s.get("enabled")]
                show(off)
                if not a.dry and off:
                    pg.action("enableStatements", {"ids": [s["id"] for s in off], "dataSource": "datacloud"})
                print(f"{'would enable' if a.dry else 'enabled'} {len(off)} statements tagged {a.tag}")
            elif a.command == "delete":
                if not a.tag:
                    raise SystemExit("--tag is required for delete (never deletes untagged or built-in statements)")
                items = [s for s in pg.statements(a.tag) if not s.get("isReadOnly")]
                show(items)
                if not a.dry and items:
                    pg.action("deleteStatements", {"ids": [s["id"] for s in items], "dataSource": "datacloud"})
                print(f"{'would delete' if a.dry else 'deleted'} {len(items)} statements tagged {a.tag}")
        finally:
            pg.close()


if __name__ == "__main__":
    sys.exit(main())

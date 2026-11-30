"""Drive a site with Playwright and log every Salesforce Personalization (Data 360 Web SDK) event.

Usage:
  pip install playwright && playwright install chromium
  export SITE_BASE=https://example.com  APP_SOURCE_ID=<beacon guid>
  export SITE_USER=... SITE_PASS=...            # only if the site has HTTP basic auth
  python playwright_capture.py / /some/page "/article/x|.play-btn"

Each argument is a path, optionally followed by "|<css selector>" to click after load.
Events are printed (short form) and appended in full to $EVENT_LOG (default /tmp/sp_events.jsonl).
Credentials come from the environment only; never hard-code them.
"""
import base64
import json
import os
import sys
import urllib.parse

from playwright.sync_api import sync_playwright

BASE = os.environ["SITE_BASE"].rstrip("/")
APP_SOURCE_ID = os.environ["APP_SOURCE_ID"]
STATE = os.environ.get("STATE_FILE", "/tmp/sp_state.json")
LOG = os.environ.get("EVENT_LOG", "/tmp/sp_events.jsonl")
SHORT_KEYS = ("eventType", "interactionName", "pageView", "pageName", "categoryName", "contentName",
              "articleName", "email", "userId", "IDName", "sourceUrl")


def decode(body):
    try:
        return json.loads(base64.b64decode(urllib.parse.parse_qs(body)["event"][0]))
    except Exception:
        try:
            return json.loads(body)
        except Exception:
            return {}


def on_request(req):
    if f"/web/events/{APP_SOURCE_ID}" not in req.url:
        return
    for ev in decode(req.post_data or "").get("events", []):
        with open(LOG, "a") as fh:
            fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
        print("EVENT", json.dumps({k: ev[k] for k in SHORT_KEYS if ev.get(k) not in (None, "")},
                                  ensure_ascii=False), flush=True)


def open_page(p):
    browser = p.chromium.launch()
    kwargs = {"viewport": {"width": 1366, "height": 1000}}
    if os.environ.get("SITE_USER"):
        kwargs["http_credentials"] = {"username": os.environ["SITE_USER"], "password": os.environ["SITE_PASS"]}
    if os.path.exists(STATE):  # delete before testing the login form itself
        kwargs["storage_state"] = STATE
    ctx = browser.new_context(**kwargs)
    page = ctx.new_page()
    page.on("request", on_request)
    ctx.on("page", lambda pg: pg.close())  # close new tabs opened by outbound links
    return browser, ctx, page


def goto(page, path):
    page.goto(BASE + path, wait_until="networkidle", timeout=90000)
    if page.get_by_text("Continue", exact=True).count():  # hosting interstitial (e.g. Pantheon)
        page.get_by_text("Continue", exact=True).click()
        page.wait_for_load_state("networkidle", timeout=90000)
    accept = page.locator("#onetrust-accept-btn-handler")  # CMP: tracking needs consent
    if accept.count() and accept.is_visible():
        accept.click()
    page.wait_for_timeout(5000)


def main(steps):
    with sync_playwright() as p:
        browser, ctx, page = open_page(p)
        for step in steps:
            path, _, selector = step.partition("|")
            print(f"\n### {path} {selector}", flush=True)
            goto(page, path)
            if selector:
                loc = page.locator(selector).first
                if not loc.count():
                    print("!! selector not found", flush=True)
                    continue
                loc.evaluate("e => { if (e.tagName === 'A') e.target = '_blank'; }")
                loc.click(timeout=10000)
                page.wait_for_timeout(4000)
        ctx.storage_state(path=STATE)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1:] or ["/"])

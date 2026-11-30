#!/usr/bin/env python3
"""Browser test of a published MC Next form on its landing page, then the records the Form-Triggered Flow made and
any flow error mail since the run started.

    form_test.py CONFIG FORM [--empty] [--email ADDRESS] [--set field=value ...] [--wait 45]

Config (forms.<FORM>):
  url            published landing page URL (…/lp/landing-page/<urlName>-<key>)
  submit_text    button text ("Submit", "Senden")
  email_field    name of the email input; value from --email or email_template ("{ts}" = run timestamp)
  fields         [{"name", "type": text|email|textarea|combo|checkbox, "value"}]; combo value = option label
  checks         [{"label", "soql"}]; "{email}" and "{since}" (UTC start, SOQL datetime) are substituted
  error_mail     Gmail search for flow fault mails, e.g. "\\"<Flow label>\\" error"
Inputs are found by name (LWR shadow DOM is pierced by Playwright CSS); dropdowns are button comboboxes.
Load with wait_until="load": the page never reaches network idle.
"""
import argparse
import datetime as dt
import sys
import time

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from mcn_common import GATEWAY, Gmail, Org, load_config, project_path, short  # noqa: E402


def fill(pg, f, value):
    kind, name = f["type"], f["name"]
    if kind == "combo":
        pg.locator(f'button[name="{name}"]').click()
        pg.wait_for_timeout(700)
        pg.get_by_role("option", name=value, exact=True).first.click()
        pg.wait_for_timeout(300)
    elif kind == "checkbox":
        if value in (True, "true", "1", "yes"):
            pg.locator(f'input[name="{name}"]').check(force=True)
    elif kind == "textarea":
        pg.locator(f'textarea[name="{name}"]').fill(str(value))
    else:
        pg.locator(f'input[name="{name}"]').fill(str(value))


def invalid_count(pg):
    return pg.evaluate("""() => { let n = 0; const walk = r => { r.querySelectorAll('*').forEach(e => {
        if (e.getAttribute && (e.getAttribute('aria-invalid') === 'true' || (e.classList && e.classList.contains('slds-has-error')))) n++;
        if (e.shadowRoot) walk(e.shadowRoot); }); }; walk(document); return n; }""")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("form")
    ap.add_argument("--empty", action="store_true", help="only submit the empty form and check that it is blocked")
    ap.add_argument("--email")
    ap.add_argument("--set", action="append", default=[], metavar="field=value")
    ap.add_argument("--wait", type=int, default=45, help="seconds to wait for the flow before the checks")
    a = ap.parse_args()
    cfg = load_config(a.config)
    fc = cfg["forms"][a.form]
    out = project_path(cfg, fc.get("out_dir", "form_test"))
    out.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%m%d%H%M%S")
    email = a.email or fc["email_template"].format(ts=ts)
    over = dict(s.split("=", 1) for s in a.set)
    since = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 1100})
        pg.goto(fc["url"], wait_until="load", timeout=120000)
        pg.wait_for_timeout(fc.get("load_ms", 10000))
        button = pg.get_by_text(fc["submit_text"], exact=True).first
        if a.empty:
            button.click()
            pg.wait_for_timeout(3000)
            n = invalid_count(pg)
            pg.screenshot(path=str(out / f"{ts}_empty.png"), full_page=True)
            print(f"empty submit: {n} error markers -> {'blocked (ok)' if n else 'NOT blocked'}")
            b.close()
            return
        for f in fc["fields"]:
            value = email if f["name"] == fc["email_field"] else over.get(f["name"], f.get("value"))
            if value not in (None, ""):
                fill(pg, f, value)
        pg.screenshot(path=str(out / f"{ts}_filled.png"), full_page=True)
        button.click()
        pg.wait_for_timeout(9000)
        n = invalid_count(pg)
        pg.screenshot(path=str(out / f"{ts}_after.png"), full_page=True)
        b.close()
    print(f"submitted as {email}" + (f" — {n} error markers left, see {ts}_after.png" if n else ""))
    if n:
        return

    time.sleep(a.wait)
    org = Org(cfg["org"], cfg.get("api", "v68.0"), cfg.get("host_guard"))
    for c in fc.get("checks", []):
        recs = org.query(c["soql"].format(email=email, since=since))
        rows = [" | ".join(f"{k}={v}" for k, v in r.items() if k != "attributes" and not isinstance(v, dict))
                for r in recs[:3]]
        print(f"{c['label']}: {len(recs)}" + ("".join(f"\n  {r}" for r in rows) if rows else ""))
    if fc.get("error_mail"):
        g = Gmail(cfg.get("gmail_gateway", GATEWAY))
        ids = g.search(f"{fc['error_mail']} newer_than:1h", 5)
        fresh = []
        for mid in ids:
            text = g.body(mid)
            if "Error" in text:
                fresh.append(text)
        print(f"flow error mails in the last hour: {len(fresh)}")
        if fresh:
            body = fresh[0].split("--- BODY ---")[-1]
            i = body.find("Error")
            print("  " + short(" ".join(body[max(0, i - 100):i + 600].split()), 600))


if __name__ == "__main__":
    main()

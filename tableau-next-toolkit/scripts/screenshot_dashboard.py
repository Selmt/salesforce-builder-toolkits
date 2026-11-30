#!/usr/bin/env python3
"""Screenshot the pages of a Tableau Next dashboard in headless Chromium (read-only), for the design review.

Logs in through `sf org open --url-only`, opens the dashboard, clicks each page tab by its label and saves one PNG
per page, plus one per scroll step. Scrolling happens at the right page edge so charts and tables do not catch the
wheel. Prints only the file paths.

    python3 screenshot_dashboard.py My_Dashboard                          # the first page as it opens
    python3 screenshot_dashboard.py My_Dashboard "Overview" "Details" --scroll 2 --org my-alias
    python3 screenshot_dashboard.py My_Dashboard "Overview" --height 2400 --wait 30 --out /tmp/shots

Needs `pip install playwright && playwright install chromium`. --org defaults to `target-org` in .sf/config.json.
"""
import argparse, json, os, re, subprocess, sys, time


def default_org():
    try:
        return json.load(open(os.path.join(os.getcwd(), ".sf", "config.json")))["target-org"]
    except (OSError, KeyError, ValueError):
        return None


def login_url(org, dashboard):
    r = subprocess.run(["sf", "org", "open", "--url-only", "-p", f"/tableau/dashboard/{dashboard}/view", "-o", org, "--json"],
                       capture_output=True, text=True)
    try:
        return json.loads(r.stdout)["result"]["url"]
    except (ValueError, KeyError):
        sys.exit(f"sf org open failed for {org}: {r.stdout[-300:]} {r.stderr[-300:]}")


def click_tab(pg, label):
    for loc in (pg.get_by_role("button", name=label, exact=True), pg.get_by_text(label, exact=True)):
        if loc.count():
            loc.first.click(timeout=60000)
            return True
    print(f"tab not found: {label}", file=sys.stderr)
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("dashboard", help="dashboard API name")
    ap.add_argument("pages", nargs="*", help="page tab labels; none = the page that opens first")
    ap.add_argument("--org", default=default_org())
    ap.add_argument("--scroll", type=int, default=1, help="extra screenshots per page, each one screen further down")
    ap.add_argument("--width", type=int, default=1800)
    ap.add_argument("--height", type=int, default=1400)
    ap.add_argument("--wait", type=int, default=40, help="seconds for the charts to load after opening or switching page")
    ap.add_argument("--out", default="/tmp")
    a = ap.parse_args()
    if not a.org:
        sys.exit("no --org and no target-org in .sf/config.json")
    from playwright.sync_api import sync_playwright
    os.makedirs(a.out, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        pg = b.new_page(viewport={"width": a.width, "height": a.height})
        pg.goto(login_url(a.org, a.dashboard), wait_until="domcontentloaded", timeout=120000)
        time.sleep(a.wait)
        for label in a.pages or [None]:
            if label and not click_tab(pg, label):
                continue
            if label:
                time.sleep(a.wait)
            stem = f"{a.out}/{a.dashboard}_{re.sub(r'[^A-Za-z0-9]+', '_', label or 'first')}"
            pg.screenshot(path=f"{stem}_1.png")
            print(f"{stem}_1.png")
            pg.mouse.move(a.width - 30, a.height // 2)
            for i in range(a.scroll):
                for _ in range(4):
                    pg.mouse.wheel(0, int(a.height * 0.2))
                    time.sleep(1.5)
                time.sleep(min(a.wait, 25))
                pg.screenshot(path=f"{stem}_{i + 2}.png")
                print(f"{stem}_{i + 2}.png")
            pg.mouse.wheel(0, -20 * a.height)
            time.sleep(3)
        b.close()


if __name__ == "__main__":
    main()

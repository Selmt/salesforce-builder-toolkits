"""Send prompts to Coworker in a headless browser and print the answers.

    python3 coworker_chat.py -o <org> --tag run1 "First prompt" "Follow-up prompt"

Logs in with the sf CLI session (sf org open --url-only), opens Coworker with the "Ask" button, sends each prompt
in one chat and waits until the answer is stable and no hand-off is running. Screenshots: <tag>_<n>.png.
Needs: pip install playwright && playwright install chromium. Run one instance at a time per org: parallel
logins can fail to find the Ask button.
"""
import argparse, json, subprocess, time
from playwright.sync_api import sync_playwright

BUSY = ("Thinking", "Delegated:", "Generating")

ap = argparse.ArgumentParser()
ap.add_argument("-o", "--org", required=True)
ap.add_argument("--tag", default="coworker")
ap.add_argument("--max-wait", type=int, default=360, help="seconds per prompt")
ap.add_argument("prompts", nargs="+")
a = ap.parse_args()

out = subprocess.run(["sf", "org", "open", "-o", a.org, "--url-only", "--json", "-p", "/lightning/page/home"],
                     capture_output=True, text=True)
url = json.loads(out.stdout)["result"]["url"]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1600, "height": 1200})
    pg.goto(url, wait_until="domcontentloaded", timeout=120000)
    pg.wait_for_timeout(20000)
    pg.get_by_role("button", name="Ask").first.click()
    pg.wait_for_timeout(12000)
    for n, msg in enumerate(a.prompts):
        box = pg.locator("[contenteditable='true']").last
        box.click()
        pg.keyboard.insert_text(msg)
        pg.wait_for_timeout(800)
        box.press("Enter")
        t0, last, stable = time.time(), "", 0
        while time.time() - t0 < a.max_wait:
            pg.wait_for_timeout(10000)
            txt = pg.locator("main").inner_text() if pg.locator("main").count() else pg.inner_text("body")
            stable = stable + 1 if txt == last else 0
            last = txt
            busy = any(k in txt[-400:] for k in BUSY)
            if stable >= 3 and not busy and time.time() - t0 > 30:
                break
        pg.screenshot(path=f"{a.tag}_{n}.png", full_page=True)
        i = last.rfind(msg[:40])
        print(f"===== turn {n + 1} ({int(time.time() - t0)} s) =====")
        print(last[i:] if i >= 0 else last[-4000:])
    b.close()

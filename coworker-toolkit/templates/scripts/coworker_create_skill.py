"""Create a skill scoped to Coworker by asking Coworker to create it (headless browser).

    python3 coworker_create_skill.py -o <org> --label "Campaign Review" \
        --description "Use to ..." --content campaign_review.md

Skills created through the Connect API have no agent (AiSkill.PrimaryAgent is null) and Coworker can't load them;
skills created in Coworker get PrimaryAgent = SearchAgent and are active at once. The script opens Skills → New,
pastes name, description and instructions, and clicks Confirm on the proposal card.
Verify afterwards:
    sf data query -o <org> -q "SELECT Name, ApiName, PrimaryAgent FROM AiSkill ORDER BY CreatedDate DESC LIMIT 3"
and compare the text with GET /services/data/v68.0/einstein/ai-skills/<ApiName>.
"""
import argparse, json, subprocess
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("-o", "--org", required=True)
ap.add_argument("--label", required=True)
ap.add_argument("--description", required=True, help="max 255 characters")
ap.add_argument("--content", required=True, help="file with the instructions (Markdown)")
ap.add_argument("--tag", default="create_skill")
a = ap.parse_args()

if len(a.description) > 255:
    raise SystemExit(f"description is {len(a.description)} characters; the limit is 255")
body = open(a.content).read().strip()
msg = (f'Create a skill named "{a.label}". Description: {a.description} '
       f"Use exactly these instructions, word for word, do not rewrite them:\n\n{body}\n\n"
       "Do not ask me anything else, create and save it now.")

out = subprocess.run(["sf", "org", "open", "-o", a.org, "--url-only", "--json", "-p", "/lightning/page/home"],
                     capture_output=True, text=True)
url = json.loads(out.stdout)["result"]["url"]


def wait_stable(pg, max_s):
    last, same = "", 0
    for _ in range(max_s // 10):
        pg.wait_for_timeout(10000)
        t = pg.locator("main").last.inner_text() if pg.locator("main").count() else pg.inner_text("body")
        same = same + 1 if t == last else 0
        last = t
        if same >= 2:
            break
    return last


with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1600, "height": 1400})
    pg.goto(url, wait_until="domcontentloaded", timeout=120000)
    pg.wait_for_timeout(20000)
    pg.get_by_role("button", name="Ask").first.click()
    pg.wait_for_timeout(12000)
    pg.locator("text=Skills").locator("visible=true").first.click()
    pg.wait_for_timeout(10000)
    pg.get_by_role("button", name="New", exact=True).first.click()
    pg.wait_for_timeout(15000)
    wait_stable(pg, 60)
    box = pg.locator("[contenteditable='true']").last
    box.click()
    pg.keyboard.insert_text(msg)
    pg.wait_for_timeout(1000)
    box.press("Enter")
    wait_stable(pg, 300)
    pg.screenshot(path=f"{a.tag}_proposal.png", full_page=True)
    pg.get_by_role("button", name="Confirm", exact=True).last.click()
    t = wait_stable(pg, 240)
    pg.screenshot(path=f"{a.tag}_done.png", full_page=True)
    print(t[-1200:])
    b.close()

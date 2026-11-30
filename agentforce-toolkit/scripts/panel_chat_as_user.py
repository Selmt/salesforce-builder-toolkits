#!/usr/bin/env python3
"""Chat with an employee agent in the real Agentforce panel as another user (admin "Log in as").

    python3 panel_chat_as_user.py --org <alias> --user <userId|me> --record <recordId> \
        --agent "<Agent label>" [--app <Lightning app id>] "prompt 1" "prompt 2" ...

Why: `sf agent preview` always runs as the CLI user, so territory scope, sharing, field access and Data 360
policies only show up when you test as the rep. See lessons/06-preview-and-testing.md.

Output: screenshots in /tmp/panel (00_open = panel after opening, 00_agent = after choosing the agent,
01.. = after each prompt) and the new panel text per prompt. Read the screenshots: the text capture is a
best effort and can miss rich answers.

Needs: `sf` logged in to the org as an admin with "Log in as any user", and `pip install playwright` +
`playwright install chromium`. Use the 18-character user id; check it with a SOQL query by name first.
"""
import argparse, json, os, re, subprocess, sys
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--org', required=True)
ap.add_argument('--user', required=True, help="18-char user id, or 'me'")
ap.add_argument('--record', required=True, help='record page to open (page context for the agent)')
ap.add_argument('--agent', required=True, help='agent label as shown in the panel picker')
ap.add_argument('--from-agent', help='label of the agent the panel opens on, when it is a custom agent (e.g. another employee agent)')
ap.add_argument('--app', help='Lightning app id (06m...) to open first, if the panel is app-specific')
ap.add_argument('--out', default='/tmp/panel')
ap.add_argument('prompts', nargs='+')
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

def sf(*args):
    return json.loads(subprocess.run(['sf', *args, '--json'], capture_output=True, text=True).stdout)['result']

org = sf('org', 'display', '-o', a.org)
my = org['instanceUrl'].rstrip('/')
light = my.replace('.my.salesforce.com', '.lightning.force.com')
org_id = org['id'][:15]
login_url = sf('org', 'open', '-o', a.org, '--url-only')['url']

# Label of the agent picker at the top of the panel when another agent is active (seen: "Einstein Copilot",
# "Search Agent" for the default Agentforce assistant). Not "Agentforce": that is the header button, which toggles.
PICKER = ('text=/^(Einstein Copilot|Search Agent' + ('|' + re.escape(a.from_agent) if a.from_agent else '')
          + ')$/ >> visible=true')
# CSS rules leak into innerText; match rules, not any brace (practice names like "{my}dentist" contain braces).
JUNK = re.compile(r'\{[^}]*:[^}]*;|^(Like|Dislike|Copy|Cancel|Submit|Other|\*|Loading\.\.\.)$')

def try_click(locator, timeout=2000, wait=800):
    try:
        locator.first.click(timeout=timeout); pg.wait_for_timeout(wait); return True
    except Exception:
        return False

def clear_overlays(before_panel=False):
    # Calendar/event notifications sit over the panel header and its agent picker.
    try_click(pg.get_by_text('Clear All', exact=True), 2500, 1500)
    for _ in range(6):
        if not try_click(pg.get_by_role('button', name='Dismiss notification'), 1000, 300):
            break
    if before_panel:
        # In-app guidance (feature promotions, release notes) covers the Agentforce button. Only before the
        # panel is open: these selectors and Escape also close the Agentforce panel itself.
        for sel in ('button[title="Close"]', 'button.slds-modal__close', 'button[aria-label="Close"]'):
            try_click(pg.locator(sel), 1500)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(500)

def text_lines():
    return [l for l in pg.evaluate("() => document.body.innerText").split('\n') if l.strip() and not JUNK.search(l.strip())]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_context(viewport={'width': 1600, 'height': 1000}).new_page()
    pg.goto(login_url, wait_until='domcontentloaded'); pg.wait_for_timeout(4000)
    if a.user != 'me':
        pg.goto(f'{my}/servlet/servlet.su?oid={org_id}&suorgadminid={a.user}&retURL=%2Fhome%2Fhome.jsp'
                f'&targetURL=%2Fhome%2Fhome.jsp', wait_until='domcontentloaded'); pg.wait_for_timeout(5000)
    if a.app:
        pg.goto(f'{light}/lightning/app/{a.app}', wait_until='domcontentloaded'); pg.wait_for_timeout(6000)
    pg.goto(f'{light}/lightning/r/{a.record}/view', wait_until='domcontentloaded'); pg.wait_for_timeout(12000)
    clear_overlays(before_panel=True)

    # Click the Agentforce button ONCE: it toggles, so a second click closes the panel again.
    if not try_click(pg.get_by_role('button', name=re.compile('^Agentforce$')), 15000, 8000):
        pg.screenshot(path=f'{a.out}/00_open.png'); sys.exit(f'Agentforce button not found; see {a.out}/00_open.png')
    # First use per user: "You're about to use Agentforce" notice, then sometimes an intro card.
    try_click(pg.get_by_role('button', name='Got It'), 4000, 4000)
    try_click(pg.locator('text=Get Started >> visible=true'), 2000, 4000)
    try_click(pg.get_by_role('button', name='Close This Dialog'), 1500)
    clear_overlays()
    pg.screenshot(path=f'{a.out}/00_open.png')

    # The "Say hello to Agentforce" card appears a few seconds after the panel and covers the agent picker.
    pg.wait_for_timeout(3000)
    try_click(pg.get_by_role('button', name='Get Started'), 3000, 3000)
    try_click(pg.get_by_role('button', name='Got It'), 1500, 2000)
    # The panel opens on the user's last or default agent (often the default "Agentforce" assistant).
    if pg.locator(f'text={a.agent} >> visible=true').count() == 0:
        if not try_click(pg.locator(PICKER), 8000, 2500):
            sys.exit(f'Agent picker not found; see {a.out}/00_open.png')
        try_click(pg.locator(f'text={a.agent} >> visible=true'), 8000, 1000)
        try_click(pg.get_by_role('button', name='Select', exact=True), 8000, 6000)
    try_click(pg.get_by_role('button', name='Got It'), 3000, 3000)
    pg.screenshot(path=f'{a.out}/00_agent.png')
    if pg.locator(f'text={a.agent} >> visible=true').count() == 0:
        sys.exit(f'Could not select "{a.agent}"; see {a.out}/00_agent.png')

    for i, prompt in enumerate(a.prompts, 1):
        boxes = pg.get_by_role('textbox'); box = None
        for j in range(boxes.count() - 1, -1, -1):
            label = (boxes.nth(j).get_attribute('aria-label') or '') + (boxes.nth(j).get_attribute('placeholder') or '')
            if re.search('message|ask|describe|task', label, re.I):
                box = boxes.nth(j); break
        box = box or boxes.last
        before = text_lines(); box.fill(prompt); box.press('Enter')
        # In-app guidance can pop up mid-session and swallow the Enter key; then the prompt stays in the box.
        pg.wait_for_timeout(2000)
        try:
            if prompt[:20] in (box.input_value(timeout=2000) or ''):
                if not try_click(pg.get_by_role('button', name=re.compile('^Send', re.I)), 3000, 500):
                    box.focus(); box.press('Enter')
        except Exception:
            pass
        last, stable, unchanged = None, 0, 0
        for _ in range(60):  # at most about 3 minutes per prompt
            pg.wait_for_timeout(3000); now = text_lines()
            seen = set(before)
            fresh = [l for l in now if l not in seen]
            # Progress messages ("Analysing the territory...") stay until the answer replaces them.
            # Tableau Next agent steps: "Discovering your data", "Executing SQL query", "Analyzing", "Generating".
            busy = not fresh or any(re.search(r'(Analys|Analyz|Crunching|Thinking|Working on|Loading|Looking into|Discovering|Executing|Querying|Generating|\.\.\.$|…$)', l) for l in fresh[-3:])
            unchanged = unchanged + 1 if now == last else 0
            # Data Q&A can show "Looking into the data..." for over a minute, so wait longer while busy.
            if (not busy and unchanged >= 3) or (fresh and unchanged >= 30):
                break
            last = now
        clear_overlays()
        pg.screenshot(path=f'{a.out}/{i:02d}.png')
        new = [l for l in now if l not in set(before)]
        print(f'\n=== {prompt}\n' + '\n'.join(new)[-2500:])
    b.close()

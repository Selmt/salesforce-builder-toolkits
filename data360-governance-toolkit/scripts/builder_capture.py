#!/usr/bin/env python3
"""Build one record rule in the real Policy Builder (headless) from a JSON spec, press Save and Activate, and capture
the createPolicy payload the builder sends while BLOCKING the request, so nothing is stored. The captured policyUi is
the only safe template for policies created through dg_session.py: shapes the builder did not produce can crash the
builder page for everyone.

    python3 builder_capture.py -o <org> templates/capture-specs/account_territory_role.json /tmp/captured.json

Spec (see templates/capture-specs/*.json): object [label, apiName]; take_action "all"|"any"; conditions (top-level
record conditions: field path regexes, operator, optional value); optional join {joins:[{object, alias, on:[field1
path, field2 path]}], filter {left path, operator, right path}}; users "all" or {field, operator, value}.
A field path is a list of regexes matched against the picker options in order, e.g. ["^AT", "^Account Id"] = alias AT,
field Account Id. Options read "Label / Additional Information", so anchor at the start and do not end with "$".
Limits: one join block per rule, at most 3 joins, join blocks only list DMOs (not DLOs).
"""
import argparse, json, re, sys, urllib.parse
from playwright.sync_api import sync_playwright
from dg_session import org_urls

WAIT = 3500
JS_ALIAS_INPUTS = """()=>{const o=[];const c=(r)=>{r.querySelectorAll('input').forEach(e=>{const b=e.getBoundingClientRect();
 if(b.width>0 && !e.getAttribute('aria-label') && !e.value) o.push([Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)])});
 r.querySelectorAll('*').forEach(e=>{if(e.shadowRoot)c(e.shadowRoot)})}; c(document); return o}"""


def opts(pg):
    o = pg.locator('[role=option]:visible')
    return [o.nth(i).inner_text().strip().replace('\n', ' / ') for i in range(o.count())]


def click_option(pg, pattern):
    """Match the regex against the option text, the collapsed text, and the text with newlines removed.

    A field option is often two nodes, "Label" and "Additional Information". inner_text shows them on two lines
    (printed here as "Label / Additional Information") but Playwright's text engine concatenates them with nothing
    between, and it ignores an option whose child node matches the same regex. Matching in Python and clicking the
    option avoids both.
    """
    loc = pg.locator('[role=option]:visible')
    rx = re.compile(pattern)
    for i in range(loc.count()):
        raw = loc.nth(i).inner_text()
        forms = (raw, raw.replace('\n', ' / '), raw.replace('\n', ''), re.sub(r'\s+', ' ', raw).strip())
        if any(rx.search(form) for form in forms):
            loc.nth(i).click(); pg.wait_for_timeout(WAIT); return
    raise SystemExit(f'no option matches {pattern!r}; options: {opts(pg)[:40]}')


def choose(pg, button, pattern):
    button.click(); pg.wait_for_timeout(2500); click_option(pg, pattern)


def pick_path(pg, inp, path):
    inp.click(); pg.wait_for_timeout(3000)
    for step in path:
        click_option(pg, step)


def set_alias(pg, alias):
    x, y = pg.evaluate(JS_ALIAS_INPUTS)[-1]
    pg.mouse.click(x, y); pg.wait_for_timeout(800); pg.keyboard.type(alias); pg.keyboard.press('Tab'); pg.wait_for_timeout(2500)


def start_rule(pg, light, label, api):
    pg.goto(f'{light}/runtime_cdp/dataGovernancePolicyBuilderApp.app?mode=create&policyType=Security', wait_until='domcontentloaded')
    pg.wait_for_timeout(20000)
    pg.locator('input[type=text]:visible').first.fill('ZZ Capture Do Not Save'); pg.wait_for_timeout(1500)
    pg.get_by_label('Authorization Level').first.click(timeout=8000); pg.wait_for_timeout(2000)
    click_option(pg, 'Internal')
    pg.locator('button:visible', has_text=re.compile('^Next$')).last.click(timeout=8000); pg.wait_for_timeout(8000)
    choose(pg, pg.locator('button[aria-label="Resource"]:visible').first, '^Record')
    choose(pg, pg.locator('button[aria-label="Action"]:visible').first, '^Allow access')
    inp = pg.locator('input[aria-label="Apply To Object"]:visible').first
    inp.click(); inp.fill(label); pg.wait_for_timeout(4000)
    pg.locator('[role=option]:visible').filter(has_text=api).first.click(timeout=8000); pg.wait_for_timeout(6000)


def add_condition(pg, idx, cond):
    if idx > 0:
        pg.locator('button:has-text("Add Condition"):visible').last.click(); pg.wait_for_timeout(3000)
    var = pg.locator('input[aria-label="Variable"]:visible').nth(idx)
    var.click(); pg.wait_for_timeout(3000)
    pg.locator('[role=option]:visible').first.click(); pg.wait_for_timeout(4000)  # the object node, e.g. "Account >"
    for step in cond['field']:
        click_option(pg, step)
    choose(pg, pg.locator('button[aria-label="Operator"]:visible').nth(idx), cond['operator'])
    if cond.get('value'):
        choose(pg, pg.locator('button[aria-label="Value"]:visible').nth(idx), cond['value'])


def add_join(pg, join):
    pg.locator('button[title="Add Join Block"]:visible').first.click(); pg.wait_for_timeout(4000)
    for i, j in enumerate(join['joins']):
        if i > 0:
            pg.locator('button[title="Add Join"]:visible').first.click(); pg.wait_for_timeout(4000)
        o = pg.locator('input[aria-label="Object"]:visible').nth(i)
        o.click(); o.fill(j['object'][0]); pg.wait_for_timeout(4000)
        pg.locator('[role=option]:visible').filter(has_text=j['object'][1]).first.click(); pg.wait_for_timeout(4000)
        set_alias(pg, j['alias'])
        pick_path(pg, pg.locator('input[aria-label="Field 1"]:visible').last, j['on'][0])
        pick_path(pg, pg.locator('input[aria-label="Field 2"]:visible').last, j['on'][1])
    f = join['filter']
    pg.locator('button[title="Add Filter"]:visible').first.click(); pg.wait_for_timeout(4000)
    pick_path(pg, pg.locator('input[aria-label="Variable"]:visible').last, f['left'])
    choose(pg, pg.locator('button[aria-label="Operator"]:visible').last, f['operator'])
    pick_path(pg, pg.locator('input[aria-label="Variable"]:visible').last, f['right'])


def set_users(pg, users):
    pg.locator('button[aria-label="Users"]:visible').first.click(); pg.wait_for_timeout(5000)
    if users == 'all':
        choose(pg, pg.locator('button[aria-label="Take Action On"]:visible').first, '^All users$')
        return
    choose(pg, pg.locator('button[aria-label="Take Action On"]:visible').first, 'all conditions')
    pg.locator('button[aria-label="Variable"]:visible').first.click(); pg.wait_for_timeout(2000)
    click_option(pg, '^' + users['field'] + '$')
    choose(pg, pg.locator('button[aria-label="Operator"]:visible').first, users.get('operator', '^Is Equal To$'))
    v = pg.locator('input[aria-label="Value"]:visible, input[placeholder*="alue"]:visible').last
    v.click(); pg.wait_for_timeout(2500)
    # "Assigned Permission" (operator "Is In") is a picker of custom permissions, not permission sets: pick the option.
    match = pg.locator('[role=option]:visible').filter(has_text=re.compile('^' + re.escape(users['value']) + '$'))
    if match.count():
        match.first.click(); pg.wait_for_timeout(2500)
    else:
        v.fill(users['value']); pg.wait_for_timeout(2500)
        match = pg.locator('[role=option]:visible').filter(has_text=re.compile(re.escape(users['value'])))
        if match.count():
            match.first.click()
        else:
            pg.keyboard.press('Enter')
        pg.wait_for_timeout(2500)


def capture(org, spec, out):
    frontdoor, light = org_urls(org)
    captured = []

    def block(route):
        body = route.request.post_data or ''
        if 'createPolicy' in urllib.parse.unquote_plus(body):
            captured.append(dict(urllib.parse.parse_qsl(body)).get('message', ''))
            route.abort(); return
        route.continue_()

    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        pg = b.new_context(viewport={'width': 1600, 'height': 1800}).new_page()
        try:
            pg.goto(frontdoor, wait_until='domcontentloaded'); pg.wait_for_timeout(5000)
            pg.context.route('**/aura**', block)
            start_rule(pg, light, *spec['object'])
            for i, c in enumerate(spec.get('conditions', [])):
                add_condition(pg, i, c)
            if spec.get('take_action') == 'any':
                choose(pg, pg.locator('button[aria-label="Take Action On"]:visible').first, 'any condition')
            if spec.get('join'):
                add_join(pg, spec['join'])
            pg.screenshot(path=out.replace('.json', '.png'), full_page=True)
            set_users(pg, spec.get('users', 'all'))
            pg.locator('button:has-text("Save and Activate"):visible').first.click(); pg.wait_for_timeout(6000)
            for name in ['Save', 'Activate', 'Confirm', 'Save and Activate']:
                loc = pg.locator(f'section[role=dialog] button:has-text("{name}"):visible, div[role=dialog] button:has-text("{name}"):visible')
                if loc.count():
                    loc.first.click(); pg.wait_for_timeout(6000); break
        finally:
            b.close()
    if not captured:
        raise SystemExit('nothing captured: the builder refused to save (open the screenshot; usually a required field is empty)')
    policy = json.loads(captured[0])['actions'][0]['params']['policyUi']
    json.dump(policy, open(out, 'w'), indent=1)
    print('captured ->', out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--org', required=True)
    ap.add_argument('spec')
    ap.add_argument('out')
    a = ap.parse_args()
    capture(a.org, json.load(open(a.spec)), a.out)

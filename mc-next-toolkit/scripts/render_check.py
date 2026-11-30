#!/usr/bin/env python3
"""Rendering check for an MC Next email: builder preview → parts under Gmail's clip limit → test sends → the HTML
Gmail and Outlook.com actually kept → headless render with a one-line verdict per part.

    render_check.py CONFIG capture          # builder Preview HTML of render.email_content_id (sandbox session)
    render_check.py CONFIG split            # top-level blocks into parts of at most render.split_kb
    render_check.py CONFIG send [--run v4]  # one mail per part to render.to (only addresses in the config)
    render_check.py CONFIG grab gmail|outlook [--run v4]   # needs the mailbox open in Chrome
    render_check.py CONFIG render gmail|outlook|preview    # verdict table; screenshots on disk only
    render_check.py CONFIG all [--run v4]   # capture, split, send, wait, grab both, render both

Config keys (render.*): email_content_id, marker (text that only the email preview contains), subject, to [list],
split_kb (85), out_dir, min_blocks (top-level element count that marks the block container, default 20),
max_width (600). Gmail print view (view=pt) drops all backgrounds; never judge backgrounds from it.
"""
import argparse
import json
import re
import sys
import time
import urllib.parse

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from mcn_common import GATEWAY, Gmail, chrome_goto, chrome_js, frontdoor, load_config, project_path  # noqa: E402


def out_dir(cfg):
    d = project_path(cfg, cfg["render"].get("out_dir", "render_check"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def parts(cfg, prefix):
    d = out_dir(cfg)
    return sorted(d.glob(f"{prefix}_*.html"), key=lambda f: int(re.search(r"_(\d+)\.html$", f.name).group(1)))


# ---------- capture ----------

def capture(cfg, _a):
    from playwright.sync_api import sync_playwright
    r = cfg["render"]
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1600, "height": 1200})
        pg.goto(frontdoor(cfg["org"], f"/lightning/r/ManagedContent/{r['email_content_id']}/view"),
                wait_until="domcontentloaded")
        pg.wait_for_timeout(15000)
        if cfg.get("host_guard") and cfg["host_guard"] not in pg.url:
            raise SystemExit("unexpected host after login")
        pg.get_by_role("button", name="Edit", exact=True).first.click(timeout=60000)
        pg.wait_for_timeout(25000)
        pg.get_by_role("button", name="Preview", exact=True).first.click()
        pg.wait_for_timeout(20000)
        best = None
        for f in pg.frames:
            try:
                h = f.content()
            except Exception:
                continue
            if r["marker"] in h and (best is None or len(h) > len(best)):
                best = h
        if not best:
            pg.screenshot(path=str(out_dir(cfg) / "capture_failed.png"))
            raise SystemExit("preview frame with the marker not found; screenshot capture_failed.png")
        b.close()
    path = out_dir(cfg) / "preview.html"
    path.write_text(best)
    print(f"captured preview.html {len(best) // 1024} KB, VML {'yes' if 'v:rect' in best else 'no'}")


# ---------- split ----------

def container(soup, min_blocks):
    node = soup.body
    for _ in range(12):
        kids = [c for c in node.find_all(recursive=False) if c.name]
        if len(kids) >= min_blocks or not kids:
            return node, kids
        node = max(kids, key=lambda k: len(str(k)))
    raise SystemExit("block container not found; lower render.min_blocks")


def split(cfg, _a):
    from bs4 import BeautifulSoup
    r = cfg["render"]
    html = (out_dir(cfg) / "preview.html").read_text()
    soup = BeautifulSoup(html, "html.parser")
    node, kids = container(soup, r.get("min_blocks", 20))
    limit = r.get("split_kb", 85) * 1024
    groups, cur, size = [], [], 0
    for k in map(str, kids):
        if cur and size + len(k) > limit:
            groups.append(cur)
            cur, size = [], 0
        cur.append(k)
        size += len(k)
    groups.append(cur)
    for old in parts(cfg, "part"):
        old.unlink()
    start, index = 0, {}
    for i, g in enumerate(groups, 1):
        node.clear()
        for k in g:
            node.append(BeautifulSoup(k, "html.parser"))
        (out_dir(cfg) / f"part_{i}.html").write_text(str(soup))
        index[i] = [start + 1, start + len(g)]
        start += len(g)
    (out_dir(cfg) / "parts.json").write_text(json.dumps(index))
    print(f"{len(kids)} blocks -> {len(groups)} parts: " + ", ".join(f"{i}: {a}-{b}" for i, (a, b) in index.items()))


# ---------- send ----------

def subject(cfg, run, i, n):
    return f"{cfg['render']['subject']} {run} {i}/{n}"


def send(cfg, a):
    to = cfg["render"]["to"]
    files = parts(cfg, "part")
    if not files:
        raise SystemExit("no parts; run split first")
    g = Gmail(cfg.get("gmail_gateway", GATEWAY))
    for rcpt in to:
        for i, f in enumerate(files, 1):
            res = g.send(rcpt, subject(cfg, a.run, i, len(files)), f.read_text())
            if "error" in res.lower()[:200]:
                print(f"send {rcpt} part {i}: {res[:160]}")
    print(f"sent {len(files)} parts to {len(to)} recipient(s), run '{a.run}'")


# ---------- grab ----------

GMAIL_OPEN = """(function(){var rows=[...document.querySelectorAll('tr.zA')];
var r=rows.find(function(x){return x.innerText.indexOf(%s)>=0;}); if(!r) return 'notfound';
r.click(); return 'clicked';})()"""
GMAIL_BODY = """(function(){var b=[...document.querySelectorAll('.a3s')].pop(); if(!b) return '';
var clipped=document.body.innerText.indexOf('Message clipped')>=0;
return JSON.stringify({clipped:clipped, html:b.innerHTML});})()"""
OL_OPEN = """(function(){var it=[...document.querySelectorAll('[role="option"]')].find(function(x){
return (x.getAttribute('aria-label')||'').indexOf(%s)>=0;}); if(!it) return 'notfound';
it.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true})); return 'clicked';})()"""
OL_SHOW = """(function(){var b=[...document.querySelectorAll('[role="main"] button')].find(function(x){
return (x.innerText||'').trim()=='Show content';}); if(b){b.dispatchEvent(new MouseEvent('click',{bubbles:true}));return 'shown';}
return 'none';})()"""
OL_BODY = """(function(){var m=document.querySelector('[role="main"]'); var b=document.querySelector('[aria-label="Message body"]');
return (m&&b&&m.innerText.indexOf(%s)>=0)?JSON.stringify({clipped:false, html:b.outerHTML}):'';})()"""


def grab(cfg, a):
    n = len(parts(cfg, "part"))
    client = a.client
    got = 0
    for i in range(1, n + 1):
        subj = subject(cfg, a.run, i, n)
        q = json.dumps(subj)
        body = ""
        if client == "gmail":
            chrome_goto("mail.google.com", "https://mail.google.com/mail/u/0/#search/" +
                        urllib.parse.quote(f'subject:"{subj}"'), wait=6)
            if chrome_js("mail.google.com", GMAIL_OPEN % q) != "clicked":
                print(f"part {i}: not in Gmail yet")
                continue
            for _ in range(6):
                time.sleep(3)
                body = chrome_js("mail.google.com", GMAIL_BODY)
                if len(body) > 2000:
                    break
        else:
            for folder in ("inbox", "junkemail"):
                chrome_goto("outlook.live.com/mail", f"https://outlook.live.com/mail/0/{folder}", wait=8)
                if chrome_js("outlook.live.com/mail", OL_OPEN % q) == "clicked":
                    break
            else:
                print(f"part {i}: not in Outlook inbox or junk")
                continue
            for _ in range(8):
                time.sleep(4)
                chrome_js("outlook.live.com/mail", OL_SHOW)
                body = chrome_js("outlook.live.com/mail", OL_BODY % q)
                if len(body) > 2000 and 'src="https' in body:
                    break
        if not body:
            print(f"part {i}: body not read")
            continue
        d = json.loads(body)
        (out_dir(cfg) / f"{client}_{i}.html").write_text(d["html"])
        (out_dir(cfg) / f"{client}_{i}.meta.json").write_text(json.dumps({"clipped": d["clipped"]}))
        got += 1
    print(f"{client}: read {got}/{n} parts")


# ---------- render ----------

CHECK = """(maxw)=>{const imgs=[...document.images];
const px=e=>{const a=e.getAttribute('width')||''; const s=(e.getAttribute('style')||'').match(/(?:^|;)\\s*width:\\s*(\\d+)px/i);
return /^\\d+$/.test(a)?+a:(s?+s[1]:0);};
const wide=[...document.querySelectorAll('table,td,div,img')].filter(e=>px(e)>maxw||(e.tagName=='IMG'&&e.getBoundingClientRect().width>maxw+1)).length;
const bg=[...document.querySelectorAll('[background],[style*="background-image"]')].length;
return {h:document.body.scrollHeight, imgs:imgs.length, broken:imgs.filter(i=>!i.complete||i.naturalWidth==0).length,
bg:bg, wide:wide, text:document.body.innerText.length};}"""


def render(cfg, a):
    from playwright.sync_api import sync_playwright
    prefix = {"preview": "part"}.get(a.client, a.client)
    files = parts(cfg, prefix)
    if not files:
        raise SystemExit(f"nothing to render for {a.client}")
    index = json.loads((out_dir(cfg) / "parts.json").read_text()) if (out_dir(cfg) / "parts.json").exists() else {}
    maxw = cfg["render"].get("max_width", 600)
    font = "Segoe UI,Arial,sans-serif" if a.client == "outlook" else "Arial,Helvetica,sans-serif"
    flagged = []
    print(f"{'part':<5}{'blocks':<9}{'height':>7}{'imgs':>6}{'broken':>7}{'bg':>5}{'>' + str(maxw):>6}  verdict")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": maxw + 160, "height": 1000})
        for f in files:
            i = re.search(r"_(\d+)\.html$", f.name).group(1)
            body = f.read_text()
            doc = body if a.client == "preview" else \
                f'<html><body style="margin:0;padding:16px;font-family:{font};font-size:15px">{body}</body></html>'
            pg.set_content(doc, wait_until="networkidle", timeout=90000)
            pg.wait_for_timeout(1500)
            m = pg.evaluate(CHECK, maxw)
            meta = f.with_suffix(".meta.json")
            clipped = meta.exists() and json.loads(meta.read_text()).get("clipped")
            issues = [x for x, bad in (("broken images", m["broken"]), ("wider than body", m["wide"]),
                                       ("clipped by Gmail", clipped), ("empty", m["text"] < 50)) if bad]
            shot = out_dir(cfg) / f"{f.stem}.png"
            pg.screenshot(path=str(shot), full_page=True)
            if issues:
                flagged.append(str(shot))
            rng = "-".join(map(str, index.get(i, ["?"])))
            print(f"{i:<5}{rng:<9}{m['h']:>7}{m['imgs']:>6}{m['broken']:>7}{m['bg']:>5}{m['wide']:>6}  "
                  f"{'; '.join(issues) or 'ok'}")
        b.close()
    print("flagged screenshots:" if flagged else "no part flagged; screenshots in " + str(out_dir(cfg)))
    for s in flagged:
        print("  " + s)


def run_all(cfg, a):
    capture(cfg, a)
    split(cfg, a)
    send(cfg, a)
    print("waiting 90 s for delivery")
    time.sleep(90)
    for client in ("gmail", "outlook"):
        a.client = client
        try:
            grab(cfg, a)
            render(cfg, a)
        except SystemExit as e:
            print(f"{client}: {e}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("step", choices=["capture", "split", "send", "grab", "render", "all"])
    ap.add_argument("client", nargs="?", default="gmail", choices=["gmail", "outlook", "preview"])
    ap.add_argument("--run", default=time.strftime("%m%d-%H%M"), help="label in the subject; reuse it for grab")
    a = ap.parse_args()
    cfg = load_config(a.config)
    {"capture": capture, "split": split, "send": send, "grab": grab, "render": render, "all": run_all}[a.step](cfg, a)


if __name__ == "__main__":
    main()

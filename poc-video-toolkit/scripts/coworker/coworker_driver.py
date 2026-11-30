"""Drive Agentforce Coworker in an isolated Edge (CDP) with real, visible clicks on the built-in screen.

Environment:
  CDP_URL     CDP endpoint of the capture browser (default http://127.0.0.1:9333)
  HOST_MARK   substring the page host must contain, for example "mycompany--uat" (required)

Requires macOS, `cliclick`, `swiftc` (Xcode command line tools) and Playwright.
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

CDP_URL = os.environ.get("CDP_URL", "http://127.0.0.1:9333")
HOST_MARK = os.environ.get("HOST_MARK", "")

DEEP = """(sel)=>{function all(r,o){r.querySelectorAll(sel).forEach(e=>o.push(e));
r.querySelectorAll('*').forEach(e=>{if(e.shadowRoot)all(e.shadowRoot,o)});return o}return all(document,[])}"""

_SCREENS_SWIFT = """import AppKit
for s in NSScreen.screens {
  let id = s.deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as! UInt32
  print(CGDisplayIsBuiltin(id) == 1 ? "BUILTIN" : "EXTERNAL", CGDisplayBounds(id))
}"""
_SCREENS_BIN = Path("/tmp/coworker_screens")


def builtin_bounds() -> tuple[int, int, int, int]:
    """Global (CG) bounds of the built-in display. Read again before every take."""
    if not _SCREENS_BIN.exists():
        src = _SCREENS_BIN.with_suffix(".swift")
        src.write_text(_SCREENS_SWIFT)
        subprocess.run(["swiftc", str(src), "-o", str(_SCREENS_BIN)], check=True)
    out = subprocess.check_output([str(_SCREENS_BIN)], text=True)
    m = re.search(r"BUILTIN \(([-\d.]+), ([-\d.]+), ([\d.]+), ([\d.]+)\)", out)
    if not m:
        raise SystemExit("No built-in display found")
    return tuple(int(float(x)) for x in m.groups())  # type: ignore[return-value]


def builtin_display_index(expected_width_px: int | None = None) -> int:
    """`screencapture -D` index of the built-in display, identified by its pixel width."""
    if expected_width_px is None:
        _, _, w, _ = builtin_bounds()
        expected_width_px = w * 2  # Retina
    for n in (1, 2, 3):
        f = f"/tmp/coworker_display_{n}.png"
        if subprocess.run(["screencapture", "-x", "-D", str(n), f]).returncode:
            continue
        w = int(subprocess.check_output(["sips", "-g", "pixelWidth", f], text=True).split()[-1])
        if w == expected_width_px:
            return n
    raise SystemExit("Built-in display not found among capture displays")


class Coworker:
    def __init__(self) -> None:
        if not HOST_MARK:
            raise SystemExit("Set HOST_MARK to a substring of the expected Salesforce host")
        self.p = sync_playwright().start()
        try:
            self.b = self.p.chromium.connect_over_cdp(CDP_URL)
        except Exception as exc:
            raise SystemExit(f"No capture browser at {CDP_URL}: run scripts/start-edge-cdp.sh and log in first ({exc.__class__.__name__})")
        self.ctx = self.b.contexts[0]
        pages = [x for x in self.ctx.pages if HOST_MARK in x.url]
        if not pages:
            raise SystemExit(f"No tab on a host containing {HOST_MARK!r}")
        self.pg = pages[0]

    # --- placement -----------------------------------------------------------------------------
    def place_on_builtin(self) -> dict:
        L, T, W, H = builtin_bounds()
        s = self.ctx.new_cdp_session(self.pg)
        wid = s.send("Browser.getWindowForTarget")["windowId"]
        s.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"windowState": "normal"}})
        s.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"left": L, "top": T + 25, "width": W, "height": H - 25}})
        self.pg.bring_to_front()
        time.sleep(1.5)
        return self.assert_on_builtin()

    def assert_on_builtin(self) -> dict:
        L, T, W, H = builtin_bounds()
        g = self.pg.evaluate("({x:screenX,y:screenY,w:outerWidth,h:outerHeight})")
        inside = L <= g["x"] and g["x"] + g["w"] <= L + W and T <= g["y"] and g["y"] + g["h"] <= T + H
        assert inside, ("Browser window is not inside the built-in display", g, (L, T, W, H))
        assert HOST_MARK in self.pg.url, self.pg.url
        return g

    # --- finding and clicking ------------------------------------------------------------------
    def find(self, sel: str, text: str | None = None, last: bool = False):
        js = (f"(()=>{{const f={DEEP};return f({json.dumps(sel)}).filter(e=>{{const r=e.getBoundingClientRect();"
              f"return r.width>0&&r.height>0&&(!{json.dumps(text)}||new RegExp({json.dumps(text or '')},'i')"
              f".test((e.innerText||e.textContent||'')+' '+(e.getAttribute('aria-label')||'')+' '+(e.placeholder||'')))}})}})()")
        h = self.pg.evaluate_handle(js)
        if h.evaluate("a=>a.length") == 0:
            return None
        return h.evaluate_handle("a=>a[a.length-1]" if last else "a=>a[0]")

    def screen_xy(self, el) -> tuple[int, int]:
        r = el.evaluate("e=>{const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
        g = self.pg.evaluate("({x:screenX,y:screenY,ow:outerWidth,oh:outerHeight,iw:innerWidth,ih:innerHeight})")
        return int(g["x"] + (g["ow"] - g["iw"]) / 2 + r[0]), int(g["y"] + (g["oh"] - g["ih"]) + r[1])

    def hover(self, el, secs: float = 1.5) -> None:
        x, y = self.screen_xy(el)
        subprocess.run(["cliclick", f"m:={x},={y}"])
        time.sleep(secs)

    def click(self, el, pause: float = 0.6) -> tuple[int, int]:
        x, y = self.screen_xy(el)
        subprocess.run(["cliclick", f"m:={x},={y}"])
        time.sleep(pause)
        subprocess.run(["cliclick", f"c:={x},={y}"])
        pos = subprocess.check_output(["cliclick", "p"], text=True).strip()
        assert pos == f"{x},{y}", f"cursor at {pos}, expected {x},{y} — is someone using the mouse?"
        return x, y

    # --- composer ------------------------------------------------------------------------------
    def composer(self):
        return self.find("textarea,[contenteditable=true]", None, last=True)

    def type_prompt(self, text: str, delay: int = 35) -> None:
        self.click(self.composer(), 0.4)
        time.sleep(0.3)
        self.pg.keyboard.type(text, delay=delay)

    def send(self) -> None:
        for _ in range(2):
            b = None
            for _ in range(20):
                b = self.find("button", r"\bSend\b", last=True)
                if b and not b.evaluate("e=>e.disabled"):
                    break
                time.sleep(0.5)
            self.click(b, 0.4)
            time.sleep(2.5)
            empty = self.pg.evaluate(f"(()=>{{const f={DEEP};const c=f('[contenteditable=true],textarea')"
                                     ".filter(e=>e.getBoundingClientRect().width>200).pop();"
                                     "return !c||!(c.innerText||c.value||'').trim()})()")
            if empty:
                return
        raise RuntimeError("Prompt was not sent")

    # --- waiting and scrolling -----------------------------------------------------------------
    def busy(self) -> bool:
        return self.pg.evaluate("""(()=>{const t=document.body.innerText;const i=t.lastIndexOf('Connections');
            const tail=t.slice(Math.max(0,i-400),i).split('\\n').slice(-6).join('\\n');
            return /Thinking|Taking another look|Trying a different angle|Exploring another path/.test(tail)})()""")

    def follow_bottom(self) -> None:
        self.pg.evaluate("window.scrollTo({top:document.scrollingElement.scrollHeight,behavior:'smooth'})")

    def wait_done(self, timeout: int = 240, stable: int = 15) -> int | None:
        t0, last, since = time.time(), None, time.time()
        time.sleep(3)
        while time.time() - t0 < timeout:
            self.follow_bottom()
            key = (self.pg.evaluate("document.scrollingElement.scrollHeight"), self.pg.evaluate("document.body.innerText.length"))
            if key != last:
                last, since = key, time.time()
            if self.find("button", r"^\s*Stop", last=True) is None and not self.busy() and time.time() - since >= stable:
                return round(time.time() - t0)
            time.sleep(2)
        return None

    def review(self, prompt: str, step: int = 110, pause: float = 0.85) -> None:
        """Scroll back to the user's message and read down to the end of the answer."""
        start = self.pg.evaluate(f"""(()=>{{const f={DEEP};const p={json.dumps(prompt[:50])};
            const els=f('*').filter(e=>e.childElementCount==0&&(e.textContent||'').trim().startsWith(p));
            const el=els[els.length-1];if(!el)return 0;
            return Math.max(0, el.getBoundingClientRect().top+window.scrollY-160)}})()""")
        self.pg.evaluate(f"window.scrollTo({{top:{start},behavior:'smooth'}})")
        time.sleep(2.5)
        pos = start
        while True:
            end = self.pg.evaluate("document.scrollingElement.scrollHeight-innerHeight")
            if pos >= end:
                break
            pos = min(pos + step, end)
            self.pg.evaluate(f"window.scrollTo({{top:{pos},behavior:'smooth'}})")
            time.sleep(pause)
        time.sleep(2.5)

    # --- conversation --------------------------------------------------------------------------
    def click_ask(self) -> None:
        a = self.find("button", r"^\s*Ask\s*$")
        self.hover(a, 1.2)
        self.click(a, 0.3)
        time.sleep(6)

    def ask_new(self, prompt: str, from_header: bool = True) -> int | None:
        if from_header:
            self.click_ask()
        else:
            self.click(self.find("a,button", "New chat"), 0.4)
            time.sleep(4)
        return self.follow_up(prompt)

    def follow_up(self, prompt: str) -> int | None:
        self.type_prompt(prompt)
        time.sleep(1)
        self.send()
        r = self.wait_done()
        self.review(prompt)
        return r

    def confirm(self) -> bool:
        b = self.find("button", r"^\s*Confirm\s*$", last=True)
        if not b:
            return False
        self.hover(b, 1.5)
        self.click(b, 0.3)
        self.wait_done()
        self.review("Confirm")
        return True

    # Delegated custom agent ("Use <AGENT> to ...") --------------------------------------------
    PROPOSAL = r'Say yes to confirm|say "?yes"? to confirm|Just say "?yes|Looks good\?|look good\?|Everything look'

    def last_reply(self) -> str:
        t = self.pg.evaluate("document.body.innerText")
        i, j = t.rfind("Heard back from"), t.rfind("Connections")
        return t[i if i >= 0 else max(0, j - 1500):j]

    def delegate_turn(self, prompt: str, rules: list[tuple[str, str]], first: bool = False, yes: bool = True, max_clar: int = 4) -> None:
        """Send a prompt, answer the agent's clarifying questions with `rules`, then confirm the proposal."""
        (self.ask_new if first else self.follow_up)(prompt)
        rules = rules + [(r"Shall I confirm|should I go ahead|Would you like to go ahead", "Yes")]
        for _ in range(max_clar):
            r = self.last_reply()
            if re.search(self.PROPOSAL, r, re.I) or self.find("button", r"^\s*Confirm\s*$", last=True):
                break
            hit = [rep for rx, rep in rules if re.search(rx, r)]
            if not hit:
                break
            self.follow_up(hit[0])
        if yes and not self.confirm() and re.search(self.PROPOSAL, self.last_reply(), re.I):
            self.follow_up("Yes")

    # --- start state ---------------------------------------------------------------------------
    def close_ask_tabs(self) -> int:
        n = self.pg.evaluate(f"""(()=>{{const f={DEEP};let k=0;f('a').filter(a=>/^\\*?\\s*Ask:/.test(a.title||'')).forEach(a=>{{
            const li=a.closest('li')||a.parentElement;const b=li&&li.querySelector('button[title^=Close],button[aria-label^=Close]');
            if(b){{b.click();k++}}}});return k}})()""")
        time.sleep(2)
        return n

    def close_system_banner(self) -> str:
        """Close the org-wide system message with its own close link (never a generic 'Close' match)."""
        return self.pg.evaluate("""()=>{const a=document.querySelector('div.slds-notify_alert.system-message');
            if(!a)return 'none';const c=a.parentElement.querySelector('a.close-btn');if(!c)return 'nobutton';c.click();return 'closed'}""")

    def reset(self, url: str) -> None:
        self.pg.goto(url, wait_until="domcontentloaded")
        time.sleep(8)
        self.close_ask_tabs()
        self.close_system_banner()
        time.sleep(1)


# --- recording ---------------------------------------------------------------------------------
def start_recording(path: str, seconds: int) -> subprocess.Popen:
    """Record the built-in display with clicks shown. Stopping early truncates the file: use -V."""
    n = builtin_display_index()
    pr = subprocess.Popen(["screencapture", "-v", "-k", "-x", "-D", str(n), "-V", str(seconds), os.path.abspath(path)])
    time.sleep(2.5)
    return pr


def wait_recording(pr: subprocess.Popen) -> None:
    pr.wait(timeout=3600)

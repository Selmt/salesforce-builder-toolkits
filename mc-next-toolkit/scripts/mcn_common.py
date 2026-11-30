"""Shared helpers for the MC Next test tools: project config, org REST, the local Gmail MCP gateway, Chrome tabs.

Tokens and front-door URLs stay inside the process; nothing here prints or stores them.
"""
import json
import os
import pathlib
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

GATEWAY = "<gmail-gateway-url>"


def load_config(path):
    """Project config (JSON). Relative paths inside it resolve against the project root (the config's parent's parent
    when the file sits in <project>/config/, otherwise the config's folder)."""
    p = pathlib.Path(path).resolve()
    cfg = json.loads(p.read_text())
    cfg["_root"] = p.parent.parent if p.parent.name == "config" else p.parent
    return cfg


def project_path(cfg, rel):
    return (cfg["_root"] / rel).resolve()


def short(text, n=300):
    text = text if isinstance(text, str) else json.dumps(text, ensure_ascii=False)
    return text if len(text) <= n else text[:n] + "…"


# ---------- org ----------

class Org:
    """REST calls with the CLI's session for one org alias. Refuses an instance whose host lacks `host_guard`."""

    def __init__(self, alias, api="v68.0", host_guard=None):
        def sf(*args):
            out = subprocess.run(["sf", *args, "--json"], capture_output=True, text=True).stdout
            return (json.loads(out or "{}").get("result") or {})
        r = sf("org", "display", "-o", alias)
        # Recent CLIs mask the token in `org display`; show-access-token returns the real one.
        tok = sf("org", "auth", "show-access-token", "--target-org", alias).get("accessToken") or r.get("accessToken")
        self.alias, self.api = alias, api
        self.instance, self._token = r["instanceUrl"].rstrip("/"), tok
        if host_guard and host_guard not in self.instance:
            raise SystemExit(f"org {alias} resolves to an unexpected host; expected '{host_guard}'")

    def call(self, method, path, body=None):
        url = path if path.startswith("http") else f"{self.instance}/services/data/{self.api}/{path.lstrip('/')}"
        req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"Bearer {self._token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                raw = r.read().decode()
                return r.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            raw = e.read().decode()
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, raw

    def query(self, soql, tooling=False):
        from urllib.parse import quote
        st, res = self.call("GET", f"{'tooling/' if tooling else ''}query?q={quote(soql)}")
        if st != 200:
            raise SystemExit(f"query failed {st}: {short(res)}")
        return res["records"]


def frontdoor(alias, path):
    out = subprocess.run(["sf", "org", "open", "--url-only", "--path", path, "-o", alias, "--json"],
                         capture_output=True, text=True).stdout
    return json.loads(out)["result"]["url"]


# ---------- Gmail through the local MCP gateway ----------

class Gmail:
    """JSON-RPC to the google_workspace server behind the local MCP gateway. Handles bodies too large for a tool call."""

    def __init__(self, url=GATEWAY):
        self.url, self.sid, self.n = url, None, 0
        self._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                 "clientInfo": {"name": "mcn-tools", "version": "1"}}, True)
        self._rpc("notifications/initialized", {})

    def _rpc(self, method, params, want=False):
        body = {"jsonrpc": "2.0", "method": method, "params": params}
        if want:
            self.n += 1
            body["id"] = self.n
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.sid:
            h["Mcp-Session-Id"] = self.sid
        req = urllib.request.Request(self.url, data=json.dumps(body).encode(), headers=h, method="POST")
        with urllib.request.urlopen(req, timeout=180) as r:
            self.sid = r.headers.get("Mcp-Session-Id") or self.sid
            raw = r.read().decode()
        if not raw:
            return None
        data = [ln[5:].strip() for ln in raw.splitlines() if ln.startswith("data:")]
        return json.loads(data[-1] if data else raw)

    def tool(self, name, **args):
        r = self._rpc("tools/call", {"name": name, "arguments": args}, True)
        if not r or "result" not in r:
            raise SystemExit(f"{name} failed: {short(r)}")
        return "".join(c.get("text", "") for c in r["result"].get("content", []))

    def send(self, to, subject, html):
        return self.tool("send_gmail_message", to=to, subject=subject, body=html, body_format="html")

    def search(self, query, n=10):
        import re
        return re.findall(r"Message ID: (\w+)", self.tool("search_gmail_messages", query=query, page_size=n))

    def body(self, message_id):
        return self.tool("get_gmail_message_content", message_id=message_id)


# ---------- Chrome tabs (macOS, AppleScript) ----------

_FIND = """
on run argv
  set js to read POSIX file (item 1 of argv) as «class utf8»
  set needle to item 2 of argv
  tell application "Google Chrome"
    repeat with w from 1 to (count of windows)
      repeat with t from 1 to (count of tabs of window w)
        if (URL of tab t of window w contains needle) or (title of tab t of window w contains needle) then
          if (count of argv) > 2 then
            set URL of tab t of window w to (item 3 of argv)
            return "navigated"
          end if
          return execute tab t of window w javascript js
        end if
      end repeat
    end repeat
  end tell
  return "TAB_NOT_FOUND"
end run
"""


def chrome_js(needle, js):
    """Run JavaScript in the first Chrome tab whose URL or title contains `needle`; returns the string result.
    Needs Chrome > View > Developer > Allow JavaScript from Apple Events."""
    with tempfile.TemporaryDirectory() as d:
        scpt, jsf = os.path.join(d, "t.applescript"), os.path.join(d, "t.js")
        pathlib.Path(scpt).write_text(_FIND)
        pathlib.Path(jsf).write_text(js)
        out = subprocess.run(["osascript", scpt, jsf, needle], capture_output=True, text=True)
    res = (out.stdout or out.stderr).strip()
    if res == "TAB_NOT_FOUND":
        raise SystemExit(f"no Chrome tab matching '{needle}' — open it and sign in first")
    if "Allow JavaScript from Apple Events" in res or "not allowed" in res.lower():
        raise SystemExit("Chrome blocks AppleScript JavaScript: View > Developer > Allow JavaScript from Apple Events")
    return res


def chrome_goto(needle, url, wait=8):
    with tempfile.TemporaryDirectory() as d:
        scpt, jsf = os.path.join(d, "t.applescript"), os.path.join(d, "t.js")
        pathlib.Path(scpt).write_text(_FIND)
        pathlib.Path(jsf).write_text("")
        subprocess.run(["osascript", scpt, jsf, needle, url], capture_output=True, text=True)
    time.sleep(wait)

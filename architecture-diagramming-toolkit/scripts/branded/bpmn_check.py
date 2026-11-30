#!/usr/bin/env python3
"""
Validate a BPMN 2.0 file by importing it into bpmn-js in headless Chrome.
Prints "OK <n> warnings" plus any warning/error messages; exit code 1 on error or warnings.

Usage: bpmn_check.py file.bpmn
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import os
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

xml = Path(sys.argv[1]).read_text()
html = """<!doctype html><html><body><div id="c" style="width:2400px;height:1400px"></div><pre id="out">PENDING</pre>
<script src="https://unpkg.com/bpmn-js@17/dist/bpmn-viewer.production.min.js"></script>
<script>
const xml = %s;
const viewer = new BpmnJS({container: '#c'});
viewer.importXML(xml).then(r => {
  document.getElementById('out').textContent = 'RESULT ' + JSON.stringify({warnings: r.warnings.map(w => w.message)});
}).catch(e => {
  document.getElementById('out').textContent = 'RESULT ' + JSON.stringify({error: e.message, warnings: (e.warnings || []).map(w => w.message)});
});
</script></body></html>""" % json.dumps(xml)

with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
    f.write(html)
    page = f.name

dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--virtual-time-budget=15000", "--dump-dom", "file://" + page],
                     capture_output=True, text=True, timeout=90).stdout
marker = dom.find("RESULT ")
if marker < 0:
    print("FAILED: bpmn-js did not finish (network or script error)")
    sys.exit(1)
payload = dom[marker + 7:dom.find("</pre>", marker)]
res = json.loads(payload.replace("&quot;", '"').replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">"))
if res.get("error"):
    print("ERROR:", res["error"])
for w in res.get("warnings", []):
    print("WARNING:", w)
if res.get("error") or res.get("warnings"):
    sys.exit(1)
print("OK 0 warnings")

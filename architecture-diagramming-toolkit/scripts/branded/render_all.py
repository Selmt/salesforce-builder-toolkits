#!/usr/bin/env python3
"""
Re-render every branded diagram listed in a JSON config (SVG, PNG 2x, editable .drawio) and
validate BPMN sources. Run from the project root.

Usage: python3 <toolkit>/scripts/branded/render_all.py docs/diagrams.json [substring-filter]

Config entries:
  {"src": "docs/x/flow.bpmn", "out": "docs/x/flow-beautified", "title": "...", "subtitle": "...",
   "hero": ["Task_AI"]}
  {"src": "docs/x/seq.puml", "out": "docs/x/seq-beautified", "title": "...", "subtitle": "...",
   "legend": "sequence", "hero": "ParticipantAlias", "legend_labels": "existing=...,target=...,hero=..."}
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("FAILED %s\n%s%s" % (" ".join(cmd), r.stdout, r.stderr))
    return r.stdout.strip()


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    cfg, flt = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
    for d in json.loads(Path(cfg).read_text()):
        if flt not in d["out"]:
            continue
        if d["src"].endswith(".bpmn"):
            print(Path(d["src"]).name, run(["python3", str(HERE / "bpmn_check.py"), d["src"]]))
            run(["python3", str(HERE / "bpmn_beautify.py"), d["src"], d["out"], d["title"], d["subtitle"], ",".join(d.get("hero", []))])
        else:
            cmd = ["python3", str(HERE / "uml_beautify.py"), d["src"], d["out"], d["title"], d["subtitle"], "--legend", d.get("legend", "sequence")]
            if d.get("hero"):
                cmd += ["--hero", d["hero"]]
            if d.get("legend_labels"):
                cmd += ["--legend-labels", d["legend_labels"]]
            run(cmd)
        run(["xmllint", "--noout", d["out"] + ".svg", d["out"] + ".drawio"])
        print(run(["swift", str(HERE / "svg2png.swift"), d["out"] + ".svg", d["out"] + ".png", "2"]).splitlines()[-1])


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Draft the "prompt templates" view (what each template reads, which Apex builds each input, which
data it touches) from an SFDX project. Output is JSON rows for templates/figma/02-prompt-template-matrix.js
plus a readable text table. It is a draft: review every row against the code before publishing.

Usage (from the SFDX project root):
  python3 <toolkit>/scripts/sf-template-matrix.py [name-prefix] [--json rows.json]

How each column is found:
  template / inputs / model / retriever : genAiPromptTemplates/*.genAiPromptTemplate-meta.xml
  called by                            : Apex classes that contain the template name as a string literal
  input <- built by                    : Apex lines that put the input key into a map
                                         (inputs.put('Key', X.y(...)) / 'Key' => X.y(...)), plus custom
                                         metadata rows whose config names the key as promptInput
  reads                                : SOQL FROM objects, Data 360 objects (__dlm) and SOSL in the builder class
"""
import json
import re
import sys
from pathlib import Path

APP = Path("force-app/main/default")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
prefix = args[0].lower() if args else ""
json_out = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
if not APP.is_dir():
    sys.exit("Run from the SFDX project root (force-app/main/default not found)")

classes = {p.stem: p.read_text(errors="ignore") for p in (APP / "classes").glob("*.cls")
           if not re.search(r"test", p.stem, re.I)}


def strip_comments(src):
    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S))


SOQL = re.compile(r"\bSELECT\b[^\]';]*?\bFROM\s+([A-Za-z][A-Za-z0-9_]*)", re.I | re.S)


def own_reads(cls):
    src = strip_comments(classes.get(cls, ""))
    objs = set(SOQL.findall(src))
    objs |= set(re.findall(r"'([A-Za-z0-9_]+__dlm)'", src))
    if re.search(r"\bFIND\s+'|\[\s*FIND\b|Search\.query|Search\.find", src):
        objs.add("SOSL")
    return objs


def reads_of(cls):
    """SOQL/SOSL/Data 360 objects in the class, plus one level of delegation to project classes."""
    objs = own_reads(cls)
    src = strip_comments(classes.get(cls, ""))
    for dep in set(re.findall(r"\b([A-Z][A-Za-z0-9_]+)\.[a-zA-Z0-9_]+\s*\(", src)):
        if dep != cls and dep in classes:
            objs |= {f"{o} (via {dep})" for o in own_reads(dep)}
    return sorted(objs)


# custom metadata rows: any record with a *Class* field and an optional config naming a promptInput
cmdt = []
for f in (APP / "customMetadata").glob("*.md-meta.xml"):
    d = dict(re.findall(r"<field>(\w+)</field>\s*<value[^>]*>([^<]*)</value>", f.read_text(errors="ignore")))
    cls = next((v for k, v in d.items() if "class" in k.lower() and v), None)
    if not cls:
        continue
    cfg = next((v for k, v in d.items() if "config" in k.lower()), "") or ""
    m = re.search(r'"promptInput"\s*:\s*"([^"]+)"', cfg.replace("&quot;", '"'))
    active = next((v for k, v in d.items() if k.lower().startswith("active")), "true")
    use = next((v for k, v in d.items() if "use_case" in k.lower() or "usecase" in k.lower()), "")
    idx = re.search(r'"index"\s*:\s*"([^"]+)"', cfg.replace("&quot;", '"'))
    cmdt.append({"record": f.name.replace(".md-meta.xml", ""), "useCase": use, "class": cls,
                 "promptInput": m.group(1) if m else None, "active": active.lower() == "true",
                 "index": idx.group(1) if idx else None})

# Apex that puts a key into prompt inputs: put('Key', expr) or 'Key' => expr, across line breaks.
# Only searched in the template callers and in classes matching the prefix (scope), so unrelated
# org code that happens to put('Case', ...) does not leak in.
PUT = re.compile(r"""put\(\s*'([A-Z][A-Za-z0-9_]+)'\s*,\s*(.+?)\)\s*;|'([A-Z][A-Za-z0-9_]+)'\s*=>\s*([^,}\n]+)""", re.S)
scope_extra = set()


def builders_in(scope):
    out = {}
    for cname in scope:
        src = strip_comments(classes.get(cname, ""))
        for k1, e1, k2, e2 in PUT.findall(src):
            key, expr = (k1, e1) if k1 else (k2, e2)
            expr = " ".join(expr.split())
            calls = [(c, m) for c, m in re.findall(r"\b([A-Z][A-Za-z0-9_]+)\.([a-zA-Z0-9_]+)\s*\(", expr) if c in classes]
            if not calls:  # variable such as ctx.text: resolve "<Type> ctx = Builder.method(...)" in the same class
                var = re.match(r"([a-z][A-Za-z0-9_]*)", expr)
                if var:
                    m = re.search(r"\b%s\s*=\s*([A-Z][A-Za-z0-9_]+)\.([a-zA-Z0-9_]+)\s*\(" % re.escape(var.group(1)), src)
                    if m and m.group(1) in classes:
                        calls = [(m.group(1), m.group(2))]
            if calls:
                for c, mth in calls:
                    out.setdefault(key, set()).add((c, mth, cname, None))
            else:
                out.setdefault(key, set()).add((None, None, cname, expr[:80]))
    return out

rows = []
for f in sorted((APP / "genAiPromptTemplates").glob("*.genAiPromptTemplate-meta.xml")):
    name = f.name.split(".")[0]
    if prefix and not name.lower().startswith(prefix):
        continue
    x = f.read_text(errors="ignore")
    inputs = sorted(set(re.findall(r"<apiName>([^<]+)</apiName>", x)))
    model = (re.search(r"<primaryModel>([^<]*)", x) or [None, None])[1] or "org default"
    retr = sorted(set(re.findall(r"EinsteinSearch:([A-Za-z0-9_]+)", x)))
    callers = sorted(c for c, s in classes.items() if f"'{name}'" in s)
    scope = set(callers) | {c for c in classes if prefix and c.lower().startswith(prefix.split("_")[0])}
    scope_extra.clear(); scope_extra.update(scope)
    builders = builders_in(scope)
    in_rows = []
    for key in inputs:
        built = []
        for c, mth, where, expr in sorted(builders.get(key, []), key=lambda b: (b[0] or "", b[1] or "", b[2])):
            if c:
                built.append({"apex": f"{c}.{mth}", "reads": reads_of(c), "putIn": where})
            else:
                built.append({"apex": f"expression in {where}: {expr}", "reads": [], "putIn": where})
        for r in cmdt:
            if r["promptInput"] == key:
                built.append({"apex": r["class"], "reads": ([r["index"]] if r["index"] else []) + reads_of(r["class"]),
                              "metadata": r["record"], "active": r["active"]})
        seen, uniq = set(), []
        for b in built:
            if b["apex"] not in seen:
                seen.add(b["apex"]); uniq.append(b)
        real = [b for b in uniq if not b["apex"].startswith("expression in")]
        literal = lambda b: re.search(r":\s*'", b["apex"]) is not None
        built = real + [b for b in uniq if b not in real and not (real and literal(b))]
        in_rows.append({"input": key, "builtBy": built})
    rows.append({"template": name, "model": model, "retrievers": retr, "calledBy": callers, "inputs": in_rows})

for r in rows:
    print(f"\n== {r['template']}  | model={r['model']} | retriever={', '.join(r['retrievers']) or 'none'}")
    print(f"   called by: {', '.join(r['calledBy']) or '(not referenced by name in Apex)'}")
    for i in r["inputs"]:
        if not i["builtBy"]:
            print(f"   {i['input']:<20} <- (record input, or not put by name in scope)")
        for b in i["builtBy"]:
            off = "" if b.get("active", True) else "  [OFF]"
            print(f"   {i['input']:<20} <- {b['apex']}{off}  <- {', '.join(b['reads']) or '-'}")
if json_out:
    Path(json_out).write_text(json.dumps(rows, indent=2))
    print(f"\nwrote {json_out}")

figma_out = sys.argv[sys.argv.index("--figma") + 1] if "--figma" in sys.argv else None
if figma_out:
    def short(reads):
        seen = []
        for x in reads:
            base = x.split(" (via ")[0]
            if base not in seen:
                seen.append(base)
        return ", ".join(seen[:5]) or "-"
    js = []
    for r in rows:
        ins = []
        for i in r["inputs"]:
            if not i["builtBy"]:
                continue   # record inputs (e.g. the Case) are stated once in the view subtitle
            b = i["builtBy"][0]
            off = b.get("active", True) is False
            apex = b["apex"] + (" (OFF)" if off else "")
            ins.append([i["input"], apex, short(b["reads"]), off])
        js.append([r["template"], "TODO view", ", ".join(r["calledBy"]) or "TODO", ins,
                   ", ".join(r["retrievers"]) or "none", r["model"], "TODO: result used by / write class"])
    Path(figma_out).write_text("const ROWS = " + json.dumps(js, indent=1) + ";\n")
    print(f"wrote {figma_out}  (paste over ROWS in templates/figma/02-prompt-template-matrix.js; fill TODOs)")

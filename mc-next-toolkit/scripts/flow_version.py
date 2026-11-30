#!/usr/bin/env python3
"""New version of a Flow from the repository file through the Tooling API. Form-Triggered Flows can't be updated by
Metadata deploy ("unexpected error … (391507478)"), and a form edit needs a newer flow version before it republishes.

    flow_version.py CONFIG FLOW            # dry run: convert, compare with the latest org version, print the diff
    flow_version.py CONFIG FLOW --post     # POST tooling/sobjects/Flow {"FullName": "<FLOW>-<n+1>", "Metadata": …}
    flow_version.py CONFIG FLOW --clone    # no file: republish the latest version's Metadata as a new version

Config: flows.<FLOW>.file (path to the .flow-meta.xml). Needs API v68.0 (v64 rejects dataSpace).
The XML is converted with the latest version's Metadata as the type template (lists, booleans, numbers); a new version
POSTed with <status>Active</status> is active on create.
"""
import argparse
import json
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from mcn_common import Org, load_config, project_path, short  # noqa: E402

NS = "{http://soap.sforce.com/2006/04/metadata}"
LISTS = {
    "actionCalls", "apexPluginCalls", "assignments", "assignmentItems", "choices", "collectionProcessors", "conditions",
    "constants", "customErrors", "decisions", "dynamicChoiceSets", "environments", "fields", "filters", "formulas",
    "inputAssignments", "inputParameters", "loops", "orchestratedStages", "outputAssignments", "outputParameters",
    "processMetadataValues", "queriedFields", "recordCreates", "recordDeletes", "recordLookups", "recordRollbacks",
    "recordUpdates", "rules", "scheduledPaths", "screens", "sortOptions", "stageSteps", "stages", "steps", "subflows",
    "textTemplates", "transforms", "variables", "waitEvents", "waits", "capabilityTypes", "triggerOrderPriority",
}
NUMBERS = {"locationX", "locationY", "scale", "precision", "numberValue", "limit", "offsetNumber", "stageOrder",
           "processingOrder", "maxNumber", "minNumber"}


def convert(el, template=None):
    kids = list(el)
    if not kids:
        t = (el.text or "").strip()
        if t in ("true", "false"):
            return t == "true"
        if el.tag.replace(NS, "") in NUMBERS or isinstance(template, (int, float)) and not isinstance(template, bool):
            try:
                return int(t) if t.lstrip("-").isdigit() else float(t)
            except ValueError:
                return t
        return t
    out = {}
    for k in kids:
        name = k.tag.replace(NS, "")
        tpl = template.get(name) if isinstance(template, dict) else None
        sub = tpl[0] if isinstance(tpl, list) and tpl else tpl
        v = convert(k, sub)
        if name in LISTS or isinstance(tpl, list) or name in out:
            out.setdefault(name, [])
            if not isinstance(out[name], list):
                out[name] = [out[name]]
            out[name].append(v)
        else:
            out[name] = v
    return out


def strip(v):
    """Drop nulls and empty lists so the org's echo and the file compare on content."""
    if isinstance(v, dict):
        return {k: strip(x) for k, x in v.items() if x not in (None, [], {}) and k != "urls"}
    if isinstance(v, list):
        return [strip(x) for x in v]
    return v


def diff(a, b, path="", out=None):
    out = [] if out is None else out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append(f"- {path}{k} (only in org)")
            elif k not in b:
                out.append(f"+ {path}{k} (only in file)")
            else:
                diff(a[k], b[k], f"{path}{k}.", out)
    elif isinstance(a, list) and isinstance(b, list):
        named = all(isinstance(x, dict) and "name" in x for x in a + b)
        if named:
            diff({x["name"]: x for x in a}, {x["name"]: x for x in b}, path, out)
        elif len(a) != len(b):
            out.append(f"~ {path.rstrip('.')}: {len(a)} items in file, {len(b)} in org")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                diff(x, y, f"{path}{i}.", out)
    elif a != b:
        out.append(f"~ {path.rstrip('.')}: file {short(a, 80)} | org {short(b, 80)}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("flow")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--post", action="store_true")
    g.add_argument("--clone", action="store_true")
    a = ap.parse_args()
    cfg = load_config(a.config)
    org = Org(cfg["org"], cfg.get("api", "v68.0"), cfg.get("host_guard"))

    recs = org.query(f"SELECT Id, VersionNumber, Status FROM Flow WHERE Definition.DeveloperName = '{a.flow}' "
                     "ORDER BY VersionNumber DESC LIMIT 1", tooling=True)
    if not recs:
        raise SystemExit(f"{a.flow} not in the org; create the first version with a Metadata deploy")
    latest = recs[0]
    st, cur = org.call("GET", f"tooling/sobjects/Flow/{latest['Id']}")
    org_md = cur["Metadata"]
    nxt = latest["VersionNumber"] + 1
    print(f"{a.flow}: latest v{latest['VersionNumber']} ({latest['Status']})")

    if a.clone:
        md = org_md
    else:
        path = project_path(cfg, cfg["flows"][a.flow]["file"])
        md = convert(ET.parse(path).getroot(), org_md)
        changes = diff(strip(md), strip(org_md))
        print(f"file vs org v{latest['VersionNumber']}: {len(changes)} differences")
        for c in changes[:40]:
            print("  " + c)
        if len(changes) > 40:
            print(f"  … {len(changes) - 40} more")
        if not a.post:
            print("dry run; add --post to create v%d" % nxt)
            return
    st, res = org.call("POST", "tooling/sobjects/Flow", {"FullName": f"{a.flow}-{nxt}", "Metadata": md})
    if st >= 300:
        raise SystemExit(f"refused {st}: {short(res, 600)}")
    chk = org.query(f"SELECT VersionNumber, Status FROM Flow WHERE Id = '{res['id']}'", tooling=True)[0]
    print(f"created v{chk['VersionNumber']} {res['id']} status {chk['Status']}")


if __name__ == "__main__":
    main()

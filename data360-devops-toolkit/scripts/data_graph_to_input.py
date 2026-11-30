#!/usr/bin/env python3
"""Convert a GET /ssot/data-graphs/{name} response into a POST /ssot/data-graphs body.

    python3 data_graph_to_input.py graph-get.json [--drop-devname] > graph-post.json

Strips server state and source-org identity, restores enum casing, HTML-unescapes strings.
If the target still answers 'Unrecognized field "X"', add X to the matching STRIP set and re-run.
--drop-devname removes per-field devName (use it when authoring a graph the target has never had).
"""
import html
import json
import sys

STRIP_TOP = {
    "id", "eTag", "weakEtag", "createdBy", "createdDate", "modifiedBy", "modifiedDate", "kind", "version",
    "status", "lastRunStatus", "idDmoName", "idDmoLabel", "valuesDmoName", "valuesDmoLabel",
    "dayZeroMappingDevName", "dayZeroTransformDevName", "incrementalMappingDevName",
    "incrementalTransformDevName", "primaryObjectLabel", "extendedProperties", "dependency", "relatedSegments",
}
STRIP_NODE = {"id", "eTag", "weakEtag", "fragmentDMOName", "fragmentDMOLabel", "projectedName", "categoryDevName"}
STRIP_FIELD = {"id", "eTag", "weakEtag", "name", "sourceFieldLabel", "fieldRoles", "fieldLabel", "parentFieldLabel"}
UPPER = {"type", "usageTag", "ciFieldType", "sortOrder"}
TITLE = {"timeGranularity"}


def recase(obj):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if isinstance(v, str):
                v = html.unescape(v)
                if k in UPPER:
                    v = v.upper()
                elif k in TITLE:
                    v = v[:1].upper() + v[1:].lower()
            out[k] = recase(v)
        return out
    if isinstance(obj, list):
        return [recase(x) for x in obj]
    return obj


def clean_node(node, drop_devname):
    node = {k: v for k, v in node.items() if k not in STRIP_NODE}
    fields = []
    for f in node.get("fields") or []:
        f = {k: v for k, v in f.items() if k not in STRIP_FIELD}
        if drop_devname:
            f.pop("devName", None)
        fields.append(f)
    node["fields"] = fields
    node["relatedObjects"] = [clean_node(c, drop_devname) for c in node.get("relatedObjects") or []]
    return node


def to_input(graph, drop_devname=False):
    if "dataGraph" in graph and isinstance(graph["dataGraph"], dict):
        graph = graph["dataGraph"]
    body = {k: v for k, v in graph.items() if k not in STRIP_TOP}
    if "sourceObject" in body:
        body["sourceObject"] = clean_node(body["sourceObject"], drop_devname)
        body.setdefault("primaryObjectName", body["sourceObject"].get("name"))
    body.setdefault("label", body.get("name"))
    body.setdefault("dataspaceName", "default")
    if drop_devname:
        body.pop("devName", None)
    return recase(body)


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    graph = json.load(open(argv[0], encoding="utf-8"))
    print(json.dumps(to_input(graph, "--drop-devname" in argv), indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])

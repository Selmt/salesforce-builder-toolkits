#!/usr/bin/env python3
"""Build a dedup plan for a repeatedly exported document folder in S3.

The file-name pattern below matches a CMS/DAM export (`$Asset-<timestamp>__<document>`); adapt
NAME and `preference` for other naming schemes before trusting the plan.

Input: JSON from `aws s3api list-objects-v2 --query 'Contents[].{Key:Key,ETag:ETag,Size:Size,LastModified:LastModified}'`.

File names look like `$Asset-<export timestamp>__<document>[_<n>].pdf`. The same document is
exported repeatedly, so a document is identified by `<document>` without the timestamp and
copy suffix. Copy suffixes are 1-2 digits; longer trailing numbers are asset IDs
(`doc_de-de_<11-digit id>`) and stay part of the document identity.

Two kinds of redundancy are reported separately:
  exact      byte-identical content (same ETag and size) as a kept file
  superseded different content from an older export of a document that has a newer export

Within a document, the newest export timestamp wins. If that export has several `_<n>` files
with different content, all of them are kept: they are not provably copies.

The same content is also published under several naming schemes (`doc_de-de_<id>`,
`<brand>_<id>`, `<brand>_<type>_<id>`). A final pass keeps one file per content, preferring the
typed name because it carries the document type, then the newest export. Pass the brand prefix
with `--typed-prefix` (or TYPED_PREFIX); without it only the export timestamp decides.
"""

import argparse
import collections
import json
import os
import re

NAME = re.compile(r"\$Asset-(?P<stamp>\d{4}-\d{2}-\d{2}_[\d.]+)__(?P<doc>.+?)(?:_(?P<n>\d{1,2}))?\.(?P<ext>pdf)$")
TYPED_PREFIX = os.environ.get("TYPED_PREFIX", "")


def preference(f):
    p = re.escape(TYPED_PREFIX.lower())
    typed = 0
    if TYPED_PREFIX:
        typed = 2 if re.match(rf"{p}_[a-z]+_\d", f["doc"]) else 1 if f["doc"].startswith(TYPED_PREFIX.lower() + "_") else 0
    return (typed, f["stamp"], -f["copy"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("listing")
    parser.add_argument("--prefix", required=True, help="folder to dedup, e.g. <notifier-prefix>/<customer>/<folder>/")
    parser.add_argument("--out", required=True)
    parser.add_argument("--typed-prefix", default=None, help="brand prefix of typed file names (default: $TYPED_PREFIX)")
    args = parser.parse_args()
    global TYPED_PREFIX
    if args.typed_prefix is not None:
        TYPED_PREFIX = args.typed_prefix

    with open(args.listing, encoding="utf-8") as handle:
        objects = [o for o in json.load(handle) if o["Key"].startswith(args.prefix)]

    parsed, unparsed = [], []
    for obj in objects:
        match = NAME.search(obj["Key"].rsplit("/", 1)[-1])
        if match:
            parsed.append({**obj, "stamp": match["stamp"], "doc": match["doc"], "copy": int(match["n"] or 0)})
        else:
            unparsed.append(obj["Key"])

    by_doc = collections.defaultdict(list)
    for obj in parsed:
        by_doc[obj["doc"]].append(obj)

    keep, exact, superseded = [], [], []
    for doc, files in by_doc.items():
        newest = max(f["stamp"] for f in files)
        kept_content = {}
        for f in sorted((f for f in files if f["stamp"] == newest), key=lambda f: f["copy"]):
            content = (f["ETag"], f["Size"])
            if content in kept_content:
                exact.append({**f, "same_as": kept_content[content]})
            else:
                kept_content[content] = f["Key"]
                keep.append(f)
        for f in files:
            if f["stamp"] == newest:
                continue
            content = (f["ETag"], f["Size"])
            if content in kept_content:
                exact.append({**f, "same_as": kept_content[content]})
            else:
                superseded.append({**f, "newer": newest})

    by_content = collections.defaultdict(list)
    for f in keep:
        by_content[(f["ETag"], f["Size"])].append(f)
    keep = []
    for files in by_content.values():
        files.sort(key=preference, reverse=True)
        keep.append(files[0])
        exact += [{**f, "same_as": files[0]["Key"]} for f in files[1:]]

    plan = {
        "prefix": args.prefix,
        "objects": len(objects),
        "documents": len(by_doc),
        "keep": sorted(f["Key"] for f in keep),
        "remove_exact": sorted(f["Key"] for f in exact),
        "remove_superseded": sorted(f["Key"] for f in superseded),
        "unparsed_kept": sorted(unparsed),
        "kept_multi_copy_docs": sorted(
            doc for doc, files in by_doc.items()
            if sum(1 for f in keep if f["doc"] == doc) > 1
        ),
    }
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(plan, handle, indent=1, ensure_ascii=False)

    print(json.dumps({
        "objects": plan["objects"],
        "documents": plan["documents"],
        "keep": len(plan["keep"]),
        "remove_exact": len(plan["remove_exact"]),
        "remove_superseded": len(plan["remove_superseded"]),
        "unparsed_kept": len(plan["unparsed_kept"]),
        "docs_keeping_more_than_one_file": len(plan["kept_multi_copy_docs"]),
    }, indent=2))


if __name__ == "__main__":
    raise SystemExit(main())

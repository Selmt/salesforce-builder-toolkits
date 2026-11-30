#!/usr/bin/env python3
"""Add a new version to a retrieved GenAiPromptTemplate and make it the active version.

Published prompt template versions are immutable: deploying an edited published version
reports `Changed` but the org keeps the old content. To change a template headlessly, copy the
active version, edit the copy, give it the next version number and point
activeVersionIdentifier at it.

    sf project retrieve start --metadata "GenAiPromptTemplate:<Name>" -o <org> \
        --target-metadata-dir /tmp/pt --unzip
    python3 scripts/prompt_template_add_version.py \
        /tmp/pt/unpackaged/unpackaged/genAiPromptTemplates/<Name>.genAiPromptTemplate \
        --replace <Old_Retriever_Api_Name>=<New_Retriever_Api_Name> \
        --replace "<label>Old Label</label>=<label>New Label</label>"
    # package.xml <version> must be 66.0 or later for activeVersionIdentifier
    sf project deploy start --metadata-dir /tmp/pt/unpackaged/unpackaged -o <org>

Retrieve again afterwards and check that activeVersionIdentifier ends in the new number.
"""

import argparse
import re


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("template")
    parser.add_argument("--replace", action="append", default=[], metavar="OLD=NEW",
                        help="literal replacement applied only inside the new version")
    args = parser.parse_args()

    text = open(args.template, encoding="utf-8").read()
    active = re.search(r"<activeVersionIdentifier>(.*?)</activeVersionIdentifier>", text)
    if not active:
        raise SystemExit("No activeVersionIdentifier: activate the template once in Prompt Builder first.")
    active_id = active.group(1)
    blocks = re.findall(r"    <templateVersions>.*?</templateVersions>\n", text, re.S)
    current = next((b for b in blocks if f"<versionIdentifier>{active_id}</versionIdentifier>" in b), None)
    if current is None:
        raise SystemExit(f"Active version {active_id} not found among templateVersions.")

    prefix, number = active_id.rsplit("_", 1)
    highest = max(int(v.rsplit("_", 1)[1]) for v in re.findall(r"<versionIdentifier>(.*?)</versionIdentifier>", text)
                  if v.startswith(prefix + "_"))
    new_id = f"{prefix}_{highest + 1}"

    new_block = current.replace(f"<versionIdentifier>{active_id}</versionIdentifier>",
                                f"<versionIdentifier>{new_id}</versionIdentifier>")
    for pair in args.replace:
        old, new = pair.split("=", 1)
        if old not in new_block:
            raise SystemExit(f"'{old}' does not occur in the active version.")
        new_block = new_block.replace(old, new)
    if "<status>Published</status>" not in new_block:
        new_block = re.sub(r"<status>\w+</status>", "<status>Published</status>", new_block, count=1)

    text = text.replace(current, current + new_block)
    text = text.replace(f"<activeVersionIdentifier>{active_id}</activeVersionIdentifier>",
                        f"<activeVersionIdentifier>{new_id}</activeVersionIdentifier>")
    open(args.template, "w", encoding="utf-8").write(text)
    print(f"added {new_id} (copied from {active_id}) and set it active")


if __name__ == "__main__":
    raise SystemExit(main())

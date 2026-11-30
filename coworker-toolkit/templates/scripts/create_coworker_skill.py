#!/usr/bin/env python3
"""Create a Coworker AI Skill through POST /services/data/v68.0/einstein/ai-skills (see ../../SKILLS.md).

Dry run by default: prints the request. --apply creates the skill, --publish also publishes version 1.
Activation stays in Skill Builder. Uses the sf CLI's authentication for the org alias.
"""
import argparse
import json
import subprocess
import sys
import tempfile

API = "/services/data/v68.0"


def sf(args):
    r = subprocess.run(["sf", *args], capture_output=True, text=True, timeout=180)
    return r.returncode, (r.stdout or r.stderr)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-o", "--org", required=True)
    p.add_argument("--name", required=True, help="developerName")
    p.add_argument("--label", required=True)
    p.add_argument("--description", required=True, help="max 255 characters, start with 'Use to ...'")
    p.add_argument("--content", required=True, help="Markdown file with the instructions")
    p.add_argument("--definitions", help="Markdown file appended to the content (shared definitions)")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--publish", action="store_true")
    a = p.parse_args()

    if len(a.description) > 255:
        sys.exit(f"description is {len(a.description)} characters; the API cuts it at 255")
    content = open(a.content).read()
    if a.definitions:
        content += "\n" + open(a.definitions).read()
    body = {"developerName": a.name, "label": a.label, "description": a.description, "content": content}

    if not a.apply:
        print(f"POST {API}/einstein/ai-skills ({len(content)} characters of content)")
        print(json.dumps({k: v for k, v in body.items() if k != "content"}, indent=2))
        return

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(body, f)
    code, out = sf(["api", "request", "rest", f"{API}/einstein/ai-skills", "--method", "POST",
                    "--body", f"@{f.name}", "-o", a.org])
    if code != 0 or a.name not in out:
        sys.exit(f"create failed: {out[:500]}")
    print(f"created {a.name}")

    code, out = sf(["data", "query", "-o", a.org, "--json", "-q",
                    f"SELECT Id, VersionNumber, Status FROM AiSkillVersion WHERE AiSkill.ApiName = '{a.name}'"])
    versions = json.loads(out)["result"]["records"]
    print("versions:", [(v["VersionNumber"], v["Status"]) for v in versions])

    if a.publish:
        for v in versions:
            if v["Status"] != "Published":
                sf(["data", "update", "record", "-s", "AiSkillVersion", "-i", v["Id"], "-v", "Status=Published",
                    "-o", a.org])
                print(f"published version {v['VersionNumber']}")
    print("Next: activate in Skill Builder (App Launcher > AI Skills > open the skill > Activate).")


if __name__ == "__main__":
    main()

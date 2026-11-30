#!/usr/bin/env python3
"""Which skills, plugins and plugin MCP servers your agents actually used.

Usage: python3 skill_usage.py [--days 120]

Scans Cursor agent transcripts (~/.cursor/projects/*/agent-transcripts) and Claude Code sessions
(~/.claude/projects) modified in the last --days, counts the chats in which the assistant opened a
skill (a SKILL.md path or a Skill tool call) or called a plugin MCP server, and lists:
  - each enabled Claude Code plugin (~/.claude/settings.json) with its skills, agents and uses
  - each personal skill in ~/.cursor/skills and ~/.claude/skills with its uses
Zero-use entries are candidates to disable (plugins) or archive (personal skills).
"""
import argparse
import collections
import glob
import json
import os
import re
import time

H = os.path.expanduser('~')
SKILL = re.compile(r'/([\w.-]+)/SKILL\.md')
SKILL_TOOL = re.compile(r'"skill":\s*"([^"]+)"')
NAMESPACE = re.compile(r'(plugin-[\w-]+|mcp__plugin_[\w-]+)')


def scan(days):
    cut = time.time() - days * 86400
    skills, namespaces = collections.Counter(), collections.Counter()
    files = glob.glob(f'{H}/.cursor/projects/*/agent-transcripts/**/*.jsonl', recursive=True) + \
        glob.glob(f'{H}/.claude/projects/**/*.jsonl', recursive=True)
    for f in files:
        if os.path.getmtime(f) < cut:
            continue
        sk, ns = set(), set()
        with open(f, errors='ignore') as fh:
            for line in fh:
                if 'assistant' not in line:
                    continue
                sk.update(SKILL.findall(line))
                sk.update(m.split(':')[-1] for m in SKILL_TOOL.findall(line))
                ns.update(NAMESPACE.findall(line))
        skills.update(sk)
        namespaces.update(ns)
    return skills, namespaces


def latest_version(plugin, market):
    versions = sorted(glob.glob(f'{H}/.claude/plugins/cache/{market}/{plugin}/*'), key=os.path.getmtime)
    return versions[-1] if versions else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', type=int, default=120)
    args = ap.parse_args()
    skills, namespaces = scan(args.days)

    settings = json.load(open(f'{H}/.claude/settings.json'))
    rows = []
    for key, on in settings.get('enabledPlugins', {}).items():
        if not on:
            continue
        plugin, market = key.split('@')
        d = latest_version(plugin, market)
        names = [os.path.basename(os.path.dirname(p)) for p in glob.glob(f'{d}/skills/*/SKILL.md')] if d else []
        agents = len(glob.glob(f'{d}/agents/*.md')) if d else 0
        skill_uses = sum(skills[n] for n in names)
        norm = plugin.replace('_', '-')
        mcp_uses = sum(c for ns, c in namespaces.items() if norm in ns.replace('_', '-'))
        rows.append((skill_uses + mcp_uses, key, len(names), agents, skill_uses, mcp_uses))

    print(f'## Enabled Claude Code plugins (chats using them, last {args.days} days)\n')
    print('| Plugin | Skills | Agents | Skill uses | MCP uses |\n|---|---|---|---|---|')
    for _, key, n, a, su, mu in sorted(rows):
        print(f'| {key} | {n} | {a} | {su} | {mu} |')

    print('\n## Personal skills\n')
    print('| Skill | Uses |\n|---|---|')
    for p in sorted(glob.glob(f'{H}/.cursor/skills/*/SKILL.md') + glob.glob(f'{H}/.claude/skills/*/SKILL.md')):
        name = os.path.basename(os.path.dirname(p))
        print(f"| {p.replace(H, '~')} | {skills[name]} |")


if __name__ == '__main__':
    main()

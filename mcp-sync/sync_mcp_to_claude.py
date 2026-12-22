#!/usr/bin/env python3
"""Add Cursor's MCP servers to Claude Code at user scope, via `claude mcp add-json`.

add-json rather than `add`: the -e/-H flags on `add` are variadic and swallow the
server name that follows them.

Only missing entries are added. Salesforce hosted MCP requires a separate agent
registration and is skipped. Other OAuth entries retain the fixed callback port.

Usage: sync_mcp_to_claude.py [--dry-run]
"""

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime

from agent_identity import syncable_servers

CURSOR = os.path.expanduser('~/.cursor/mcp.json')
CLAUDE = os.path.expanduser('~/.claude.json')
CALLBACK_PORT = 8787


def command_for(name, cfg):
    if 'url' in cfg:
        spec = {'type': 'sse' if cfg.get('transport') == 'sse' else 'http', 'url': cfg['url']}
        if cfg.get('headers'):
            spec['headers'] = cfg['headers']
        client_id = (cfg.get('auth') or {}).get('CLIENT_ID')
        if client_id:
            spec['oauth'] = {'clientId': client_id, 'callbackPort': CALLBACK_PORT}
    else:
        spec = {'type': 'stdio', 'command': cfg['command'], 'args': cfg.get('args', []),
                'env': cfg.get('env', {})}
    return ['claude', 'mcp', 'add-json', '-s', 'user', name, json.dumps(spec)]


def main():
    dry = '--dry-run' in sys.argv
    with open(CURSOR) as f:
        src = syncable_servers(json.load(f).get('mcpServers', {}))
    with open(CLAUDE) as f:
        have = set(json.load(f).get('mcpServers', {}))
    todo = [n for n in src if n not in have]
    print(f'{len(todo)} of {len(src)} eligible Cursor servers missing from Claude Code user scope')
    if dry or not todo:
        for n in todo:
            print('  would add', n)
        return

    shutil.copy2(CLAUDE, f"{CLAUDE}.{datetime.now():%Y%m%d%H%M%S}.bak")
    failed = []
    for name in todo:
        r = subprocess.run(command_for(name, src[name]), capture_output=True, text=True)
        if r.returncode:
            failed.append((name, (r.stderr or r.stdout).strip().splitlines()[-1:]))
    print(f'added {len(todo) - len(failed)}, failed {len(failed)}')
    for name, err in failed:
        print(f'  FAILED {name}: {err}')


if __name__ == '__main__':
    main()

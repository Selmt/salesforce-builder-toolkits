#!/usr/bin/env python3
"""Mirror Cursor's MCP servers into VS Code's user-level mcp.json.

Cursor keeps servers under `mcpServers` in ~/.cursor/mcp.json; VS Code wants them under
`servers` with an explicit `type`, and spells OAuth as `oauth.clientId` where Cursor uses
`auth.CLIENT_ID`. Salesforce hosted MCP registrations and VS Code-only entries are kept as-is.

Usage: sync_mcp_to_vscode.py [--dry-run]
"""

import json
import os
import shutil
import sys
from datetime import datetime

from agent_identity import syncable_servers

CURSOR = os.path.expanduser('~/.cursor/mcp.json')
VSCODE = os.path.expanduser('~/Library/Application Support/Code/User/mcp.json')


def convert(cfg):
    out = {}
    if 'url' in cfg:
        out['type'] = 'sse' if cfg.get('transport') == 'sse' else 'http'
        out['url'] = cfg['url']
        if cfg.get('headers'):
            out['headers'] = cfg['headers']
        client_id = (cfg.get('auth') or {}).get('CLIENT_ID')
        if client_id:
            out['oauth'] = {'clientId': client_id}
    else:
        out['type'] = 'stdio'
        out['command'] = cfg['command']
        if cfg.get('args'):
            out['args'] = cfg['args']
        for key in ('env', 'envFile', 'cwd'):
            if cfg.get(key):
                out[key] = cfg[key]
    return out


def main():
    dry = '--dry-run' in sys.argv
    with open(CURSOR) as f:
        src = json.load(f).get('mcpServers', {})

    existing = {}
    if os.path.exists(VSCODE):
        with open(VSCODE) as f:
            existing = json.load(f)
    servers = dict(existing.get('servers', {}))
    src = syncable_servers(src, servers)

    added, updated = [], []
    for name, cfg in src.items():
        new = convert(cfg)
        if name not in servers:
            added.append(name)
        elif servers[name] != new:
            updated.append(name)
        servers[name] = new
    kept = sorted(set(servers) - set(src))

    result = {**existing, 'servers': dict(sorted(servers.items()))}
    print(f'{len(src)} eligible Cursor servers -> {VSCODE}')
    print(f'  added {len(added)}, updated {len(updated)}, kept {len(kept)}')
    for n in kept:
        print(f'    kept: {n}')
    if dry or not src:
        return

    if os.path.exists(VSCODE):
        shutil.copy2(VSCODE, f"{VSCODE}.{datetime.now():%Y%m%d%H%M%S}.bak")
    os.makedirs(os.path.dirname(VSCODE), exist_ok=True)
    fd = os.open(VSCODE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    os.chmod(VSCODE, 0o600)


if __name__ == '__main__':
    main()

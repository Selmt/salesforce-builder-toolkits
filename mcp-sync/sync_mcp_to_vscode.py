#!/usr/bin/env python3
"""Mirror Cursor's MCP servers into VS Code's user-level mcp.json.

Cursor keeps servers under `mcpServers` in ~/.cursor/mcp.json; VS Code wants them under
`servers` with an explicit `type`, and spells OAuth as `oauth.clientId` where Cursor uses
`auth.CLIENT_ID`. Servers added by hand in VS Code (names not present in Cursor) are kept.

Usage: sync_mcp_to_vscode.py [--dry-run]
"""

import json
import os
import shutil
import sys
from datetime import datetime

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
    src = json.load(open(CURSOR)).get('mcpServers', {})

    existing = {}
    if os.path.exists(VSCODE):
        existing = json.load(open(VSCODE))
    servers = dict(existing.get('servers', {}))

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
    print(f'{len(src)} Cursor servers -> {VSCODE}')
    print(f'  added {len(added)}, updated {len(updated)}, VS Code-only kept {len(kept)}')
    for n in kept:
        print(f'    kept: {n}')
    if dry:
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

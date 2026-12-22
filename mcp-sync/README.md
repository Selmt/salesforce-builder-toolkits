# MCP sync

Two scripts copy eligible MCP server definitions from Cursor (`~/.cursor/mcp.json`) to
Claude Code and VS Code. They only read Cursor's file; they never change it.

## Salesforce hosted MCP (2026-12-22)

Keep `agent_identity.py` beside the scripts. Both skip `api.salesforce.com/platform/mcp/`
URLs, including sandbox, custom and My Domain routes, and preserve existing destination
registrations. If a different proxy or alias is used, check it manually before sync.
Review previously copied entries: skipping them does not migrate or revoke them.

**Conflicting guidance:** copying Cursor's client ID and matching its callback port does
not register a different agent. [Register each agent in Headless Toolkit](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/setup-overview.html)
with its own redirect, access and scope. See the [hosted MCP guide](../data360-hosted-mcp-toolkit/README.md).

## Other servers

| Script | Reads | Writes | Behaviour |
|---|---|---|---|
| `sync_mcp_to_claude.py` | `~/.cursor/mcp.json`, `~/.claude.json` | `~/.claude.json` (through `claude mcp add-json -s user`), plus a timestamped `~/.claude.json.<YYYYmmddHHMMSS>.bak` | Adds only missing user-scope servers. Existing entries are never overwritten. OAuth servers (`auth.CLIENT_ID`) get `callbackPort` 8787. |
| `sync_mcp_to_vscode.py` | `~/.cursor/mcp.json`, VS Code's user `mcp.json` | `~/Library/Application Support/Code/User/mcp.json` (mode `0600`), plus a timestamped `.bak` of the previous file | Converts eligible entries (`type`, `auth.CLIENT_ID` → `oauth.clientId`), updating same-name entries and keeping servers that exist only in VS Code. |

Both handle URL servers (`http`, or `sse` when `transport` is `sse`, with `headers`) and stdio
servers (`command`, `args`, `env`; the VS Code script also copies `envFile` and `cwd`).

## Usage

```bash
python3 sync_mcp_to_claude.py --dry-run   # list the servers it would add
python3 sync_mcp_to_claude.py
python3 sync_mcp_to_vscode.py --dry-run   # show added / updated / kept counts
python3 sync_mcp_to_vscode.py
```

Requirements: Python 3 and, for the Claude script, the `claude` CLI on `PATH`. The VS Code path is
the macOS location; change `VSCODE` at the top of the script on Linux or Windows.

## Secrets

The scripts copy server definitions as they are, including any API keys or tokens in `env` or
`headers`. Those values end up in plain text in the target config and in the `.bak` backups, just as
they are in `~/.cursor/mcp.json`. OAuth servers carry only a client ID, which is not a secret.

What gets printed:

- `sync_mcp_to_vscode.py` prints server names, counts and the target path. It never prints
  configuration values.
- `sync_mcp_to_claude.py` prints server names and counts. When `claude mcp add-json` fails, it
  prints the last line of that command's error output, which is not filtered. The script also
  passes each server's full JSON (including `env` and `headers`) as a command-line argument, so it
  is briefly visible to other local processes (for example in `ps`) while the command runs.

Clean up old `.bak` files if the configs contain secrets.

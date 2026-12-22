"""Keep Salesforce hosted MCP registrations specific to the originating agent."""

from urllib.parse import urlsplit


def is_salesforce_hosted(config):
    url = urlsplit(config.get('url') or '')
    return url.hostname == 'api.salesforce.com' and url.path.startswith('/platform/mcp/')


def syncable_servers(servers, destination=None):
    result = {}
    for name, config in servers.items():
        existing = (destination or {}).get(name, {})
        if is_salesforce_hosted(config) or is_salesforce_hosted(existing):
            print('  skipped Salesforce hosted MCP (register separately):', name)
        else:
            result[name] = config
    return result

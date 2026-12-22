"""Run with python3 -m unittest discover -s mcp-sync. No live client config or CLI."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sync_mcp_to_claude as claude
import sync_mcp_to_vscode as vscode


class AgentIdentityTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cursor = Path(tmp.name, 'cursor.json')
        self.dest = Path(tmp.name, 'destination.json')
        self.hosted = {'url': 'https://api.salesforce.com/platform/mcp/v1/data/sandbox/data360',
                       'auth': {'CLIENT_ID': 'cursor-example'}}
        self.other = {'url': 'https://example.com/mcp', 'auth': {'CLIENT_ID': 'example'}}
        self.cursor.write_text(json.dumps({'mcpServers': {
            'data': self.hosted,
            'custom': {'url': 'https://api.salesforce.com/platform/mcp/v1/d/example/custom/test'},
            'other': self.other,
            'local': {'command': 'example'},
        }}))

    def test_claude_adds_only_missing_non_salesforce_servers(self):
        self.dest.write_text(json.dumps({'mcpServers': {'local': {'command': 'keep'}}}))
        with patch.multiple(claude, CURSOR=str(self.cursor), CLAUDE=str(self.dest)), \
                patch('sys.argv', ['sync']), patch.object(claude.subprocess, 'run') as run:
            run.return_value.returncode = 0
            claude.main()
            run.assert_called_once_with(claude.command_for('other', self.other),
                                        capture_output=True, text=True)

    def test_vscode_preserves_registered_identity_even_on_name_collision(self):
        registered = {'url': self.hosted['url'], 'oauth': {'clientId': 'destination-example'}}
        self.dest.write_text(json.dumps({'servers': {'data': registered, 'other': registered}}))
        with patch.multiple(vscode, CURSOR=str(self.cursor), VSCODE=str(self.dest)), \
                patch('sys.argv', ['sync']):
            vscode.main()
        self.assertEqual(json.loads(self.dest.read_text())['servers'], {
            'data': registered, 'other': registered, 'local': {'type': 'stdio', 'command': 'example'}
        })

    def test_hosted_only_does_not_create_destination(self):
        self.cursor.write_text(json.dumps({'mcpServers': {'data': self.hosted}}))
        with patch.multiple(vscode, CURSOR=str(self.cursor), VSCODE=str(self.dest)), \
                patch('sys.argv', ['sync']):
            vscode.main()
        self.assertFalse(self.dest.exists())

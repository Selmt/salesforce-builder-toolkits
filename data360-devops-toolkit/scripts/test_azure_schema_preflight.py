"""Mock tests for azure_schema_preflight.py; no `sf` call is made.

    python3 -B -m unittest discover -s scripts -p 'test_azure_schema_preflight.py'
"""
import contextlib
import copy
import io
import json
import subprocess
import unittest
from unittest import mock

import azure_schema_preflight as tool

HOST = "https://org.example.invalid"
HIDDEN = "hidden-value"
ARGS = ["--org", "test-org", "--instance-url", HOST, "--stream", "Sample_Stream",
        "--require", "alpha", "--require", "beta"]


def fields(*names):
    return [{"name": name} for name in names]


class PreflightTest(unittest.TestCase):
    def setUp(self):
        self.instance = HOST
        self.stream = {
            "name": "Sample_Stream",
            "dataSource": "not-the-connection",
            "connectorInfo": {"connectorType": "AzureBlob", "connectorDetails": {"name": "sample_connection"}},
            "sourceFields": fields("alpha", "beta"),
            "dataLakeObjectInfo": {"fields": fields("alpha", "beta", "DataSource")},
            "advancedAttributes": {"areHeadersIncludedInFile": True, "fileName": "sample.csv",
                                   "importDirectory": "folder/", "delimiter": ",", "fileType": "CSV",
                                   "isMissingFileFailure": "false", "isDataStreamConfigValid": "true"},
        }
        self.connections = {"totalSize": 1, "connections": [
            {"name": "sample_connection", "id": "conn1", "status": "Active"}]}
        self.discovered = {"fields": fields("alpha", "beta")}
        self.failing = None
        self.calls = []

    def fake_run(self, command, **kwargs):
        self.calls.append(command)
        self.assertNotIn("shell", kwargs)
        if command[1:3] == ["org", "display"]:
            payload = {"status": 0, "result": {"instanceUrl": self.instance, "accessToken": HIDDEN}}
        elif "/data-streams/" in command[4]:
            payload = self.stream
        elif "/objects/files/fields" in command[4]:
            self.payload = kwargs.get("input")
            payload = self.discovered
        else:
            payload = self.connections
        if self.failing and self.failing in " ".join(command):
            return subprocess.CompletedProcess(command, 1, json.dumps({"message": HIDDEN}), HIDDEN)
        return subprocess.CompletedProcess(command, 0, json.dumps(copy.deepcopy(payload)), "")

    def run_tool(self, argv=None):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(tool.subprocess, "run", self.fake_run), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = tool.main(ARGS if argv is None else argv)
        self.assertEqual(err.getvalue(), "")
        for private in (HIDDEN, "sample_connection", "sample.csv", "folder/", "conn1", "example.invalid"):
            self.assertNotIn(private, out.getvalue())
        return code, json.loads(out.getvalue())

    def assert_invalid(self, reason, argv=None):
        code, report = self.run_tool(argv)
        self.assertEqual((code, report["reason"]), (2, reason))

    def posts(self):
        return [c for c in self.calls if "POST" in c]

    def test_pass_and_request_shape(self):
        code, report = self.run_tool()
        self.assertEqual((code, report["status"]), (0, "pass"))
        self.assertEqual(report["layers"]["data_lake"], {"count": 3, "missing_required": []})
        post, = self.posts()
        self.assertEqual(post[4], "/services/data/v68.0/ssot/connections/conn1/objects/files/fields")
        self.assertEqual(post[post.index("-b") + 1], "-")
        self.assertNotIn("sample.csv", " ".join(post))
        sent = json.loads(self.payload)["advancedAttributes"]
        self.assertEqual(sent["areHeadersIncludedInFile"], "true")
        self.assertEqual(sent["objectType"], "STRUCTURED_DATA")
        self.assertNotIn("isDataStreamConfigValid", sent)

    def test_missing_required_per_layer(self):
        self.stream["dataLakeObjectInfo"]["fields"] = fields("alpha", "beta__c")
        code, report = self.run_tool()
        self.assertEqual(code, 1)
        self.assertEqual(report["layers"]["data_lake"]["missing_required"], ["beta"])
        self.assertEqual(report["layers"]["source"]["missing_required"], [])

    def test_header_drift_hides_unknown_names(self):
        self.discovered["fields"] = fields("alpha", "beta", HIDDEN)
        code, report = self.run_tool()
        self.assertEqual(code, 1)
        self.assertEqual(report["header_drift"], {"discovered_not_selected": 1, "selected_not_discovered": 0})

    def test_instance_mismatch_stops_before_reads(self):
        for actual in ("https://other.example.invalid", HOST + ".other.invalid", HOST.replace("https", "http")):
            self.instance, self.calls = actual, []
            code, _ = self.run_tool()
            self.assertEqual((code, len(self.calls)), (2, 1))

    def test_failed_calls(self):
        for marker, reason in (("org display", "org_display_failed"), ("/data-streams/", "stream_read_failed"),
                               ("connectorType=", "connection_list_failed"),
                               ("files/fields", "field_discovery_failed")):
            self.failing = marker
            self.assert_invalid(reason)

    def test_error_body_with_exit_zero(self):
        self.discovered = {"errorCode": HIDDEN, "message": HIDDEN}
        self.assert_invalid("field_discovery_failed")

    def test_duplicate_or_empty_fields(self):
        self.discovered["fields"] = fields("alpha", "alpha", "beta")
        self.assert_invalid("discovered_fields_incomplete")
        self.stream["sourceFields"] = []
        self.assert_invalid("source_fields_incomplete")

    def test_connection_problems(self):
        row = {"name": "sample_connection", "id": "conn1"}
        for listing, reason in (
                ({"totalSize": 0, "connections": []}, "connection_not_unique"),
                ({"totalSize": 1, "connections": [row]}, "connection_not_active"),
                ({"totalSize": 2, "connections": [row, dict(row, id="conn2")]}, "connection_not_unique"),
                ({"totalSize": 1, "connections": [dict(row, status="Failed")]}, "connection_not_active"),
                ({"totalSize": 2, "connections": [row]}, "connection_list_incomplete")):
            self.connections = listing
            self.assert_invalid(reason)
        self.assertEqual(self.posts(), [])

    def test_unsafe_settings_never_reach_discovery(self):
        original = self.stream["advancedAttributes"]
        for change, reason in (({"fileName": "*.csv"}, "wildcard_not_supported"),
                               ({"importDirectory": "https://x.invalid/" + HIDDEN}, "unsafe_setting"),
                               ({"accountKey": HIDDEN}, "unsupported_setting"),
                               ({"fileType": "PARQUET"}, "unsupported_setting"),
                               ({"areHeadersIncludedInFile": "false"}, "headers_not_included"),
                               ({"delimiter": None}, "settings_incomplete")):
            self.stream["advancedAttributes"] = {**original, **change}
            self.assert_invalid(reason)
        self.assertEqual(self.posts(), [])

    def test_other_connector(self):
        self.stream["connectorInfo"]["connectorType"] = "AwsS3"
        self.assert_invalid("not_azure_blob")

    def test_bad_arguments_make_no_call(self):
        self.assert_invalid("invalid_arguments", ARGS[:-4])
        self.assert_invalid("invalid_arguments", ARGS + ["--token", HIDDEN])
        self.assert_invalid("invalid_required_columns", ARGS + ["--require", "alpha"])
        self.assert_invalid("invalid_instance_url", ARGS + ["--instance-url", HOST + "/path"])
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()

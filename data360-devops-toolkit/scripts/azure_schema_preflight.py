#!/usr/bin/env python3
"""Read-only schema preflight for a Data 360 Azure Blob file stream (standard library and `sf` CLI only).

    python3 -B azure_schema_preflight.py --org <alias> --instance-url https://<expected-host> \
        --stream <developer-name> --require <column> [--require <column> ...]

Compares the file's headers (connector field discovery) with the stream's source fields and data lake object
fields. The only POST is field discovery, which changes nothing.

Exit 0: every required column is in all three layers and the file headers equal the source fields.
Exit 1: a required column is missing, or headers differ from the source fields.
Exit 2: invalid input, unsupported setting, incomplete response or failed call.

Output never holds attribute values, other column names, URLs, ids or API error text.
A column being present does not prove that it is bound or that data has loaded.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from urllib.parse import quote, urlsplit

API = "/services/data/v68.0/ssot"
PAGE_SIZE = 200
MAX_PAGES = 50
TIMEOUT_SECONDS = 120
NOTE = "Column presence does not prove field binding or loaded data."

REQUIRED_SETTINGS = ("areHeadersIncludedInFile", "fileName", "importDirectory", "delimiter", "fileType",
                     "isMissingFileFailure")
ALLOWED_SETTINGS = frozenset(REQUIRED_SETTINGS) | {"objectType"}
# Status the platform adds to a stream GET; not a parser setting, so it is not sent back.
READ_ONLY_SETTINGS = frozenset({"isDataStreamConfigValid"})
WILDCARDS = ("*", "?", "[", "]", "{", "}")
SECRET_MARKERS = ("://", "sig=", "&", "accountkey", "sharedaccess", "password", "secret", "token")


class Invalid(Exception):
    """Carries a fixed reason code, never data from a response."""


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Invalid("invalid_arguments")


def parse_args(argv):
    parser = _Parser(description="Read-only Data 360 Azure file-schema preflight.", allow_abbrev=False)
    parser.add_argument("--org", required=True, help="sf CLI org alias or username")
    parser.add_argument("--instance-url", required=True, help="expected https://<host> of that org")
    parser.add_argument("--stream", required=True, help="data stream developer name")
    parser.add_argument("--require", required=True, action="append", help="column name; repeatable")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._@+-]*", args.org):
        raise Invalid("invalid_org")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", args.stream):
        raise Invalid("invalid_stream_name")
    if any(not c.strip() or not c.isprintable() for c in args.require) or len(set(args.require)) != len(args.require):
        raise Invalid("invalid_required_columns")
    args.instance_url = normalize_instance(args.instance_url)
    return args


def normalize_instance(url):
    """-> "https://<host>", or Invalid for anything that is more or less than that."""
    if not isinstance(url, str):
        raise Invalid("invalid_instance_url")
    text = url[:-1] if url.endswith("/") else url
    try:
        host = urlsplit(text).netloc
    except ValueError:
        raise Invalid("invalid_instance_url") from None
    if not re.fullmatch(r"[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+", host) or text.lower() != f"https://{host}".lower():
        raise Invalid("invalid_instance_url")
    return text.lower()


def run_sf(arguments, reason, body=None):
    """Run `sf` without a shell and return its JSON object. Output is parsed, never shown."""
    env = dict(os.environ, NO_COLOR="1", FORCE_COLOR="0")
    try:
        done = subprocess.run(["sf", *arguments], capture_output=True, text=True, timeout=TIMEOUT_SECONDS,
                              input=json.dumps(body) if body is not None else None, env=env, check=False)
        if done.returncode != 0:
            raise Invalid(reason)
        data = json.loads(done.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        raise Invalid(reason) from None
    if not isinstance(data, dict) or any(k in data for k in ("errorCode", "error", "errors")):
        raise Invalid(reason)
    return data


def check_instance(org, expected):
    data = run_sf(["org", "display", "--json", "-o", org], "org_display_failed")
    result = data.get("result")
    if data.get("status") != 0 or not isinstance(result, dict):
        raise Invalid("org_display_failed")
    if normalize_instance(result.get("instanceUrl")) != expected:
        raise Invalid("instance_mismatch")


def rest(org, path, reason, body=None):
    arguments = ["api", "request", "rest", API + path, "--method", "GET" if body is None else "POST", "-o", org]
    if body is not None:
        arguments += ["--header", "Content-Type:application/json", "-b", "-"]
    return run_sf(arguments, reason, body)


def field_names(rows, reason):
    """Names of a non-empty field list; Invalid on a missing or repeated name."""
    if not isinstance(rows, list) or not rows:
        raise Invalid(reason)
    names = [row.get("name") if isinstance(row, dict) else None for row in rows]
    if any(not isinstance(n, str) or not n for n in names) or len(set(names)) != len(names):
        raise Invalid(reason)
    return set(names)


def discovery_settings(attributes):
    """The stream's file settings as the field discovery body, after refusing anything unexpected."""
    if not isinstance(attributes, dict):
        raise Invalid("settings_missing")
    attributes = {k: v for k, v in attributes.items() if k not in READ_ONLY_SETTINGS}
    if set(attributes) - ALLOWED_SETTINGS:
        raise Invalid("unsupported_setting")
    settings = {}
    for key, value in attributes.items():
        if isinstance(value, bool):
            value = "true" if value else "false"
        if not isinstance(value, str) or not value:
            raise Invalid("settings_incomplete")
        settings[key] = value
    if any(key not in settings for key in REQUIRED_SETTINGS):
        raise Invalid("settings_incomplete")
    for key in ("areHeadersIncludedInFile", "isMissingFileFailure"):
        settings[key] = settings[key].lower()
        if settings[key] not in ("true", "false"):
            raise Invalid("unsupported_setting")
    if settings["areHeadersIncludedInFile"] != "true":
        raise Invalid("headers_not_included")
    if settings["fileType"] != "CSV" or settings.setdefault("objectType", "STRUCTURED_DATA") != "STRUCTURED_DATA":
        raise Invalid("unsupported_setting")
    delimiter = settings["delimiter"]
    if len(delimiter) != 1 or not (delimiter.isprintable() or delimiter == "\t"):
        raise Invalid("unsupported_setting")
    for key in ("fileName", "importDirectory"):
        value = settings[key]
        if any(w in value for w in WILDCARDS):
            raise Invalid("wildcard_not_supported")
        if not value.isprintable() or any(m in value.lower() for m in SECRET_MARKERS):
            raise Invalid("unsafe_setting")
    return settings


def connection_id(org, name):
    """Id of the one AzureBlob connection with exactly this name, from a complete listing."""
    rows, offset, total = [], 0, None
    for _ in range(MAX_PAGES):
        page = rest(org, f"/connections?connectorType=AzureBlob&limit={PAGE_SIZE}&offset={offset}",
                    "connection_list_failed")
        batch = page.get("connections")
        if not isinstance(batch, list) or not all(isinstance(row, dict) for row in batch):
            raise Invalid("connection_list_incomplete")
        rows += batch
        total = page.get("totalSize", total)
        if total is not None and (not isinstance(total, int) or isinstance(total, bool)):
            raise Invalid("connection_list_incomplete")
        offset += len(batch)
        more = len(rows) < total if total is not None else bool(page.get("nextPageUrl")) or len(batch) >= PAGE_SIZE
        if not more:
            break
        if not batch:
            raise Invalid("connection_list_incomplete")
    else:
        raise Invalid("connection_list_incomplete")
    ids = [row.get("id") for row in rows]
    if total is not None and len(rows) != total:
        raise Invalid("connection_list_incomplete")
    if any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids):
        raise Invalid("connection_list_incomplete")
    matches = [row for row in rows if row.get("name") == name]
    if len(matches) != 1:
        raise Invalid("connection_not_unique")
    status = matches[0].get("status")
    if str(status).lower() not in ("connected", "active"):
        raise Invalid("connection_not_active")
    return matches[0]["id"]


def preflight(org, instance_url, stream, required):
    """-> (exit code 0 or 1, report). Raises Invalid for everything that prevents a verdict."""
    check_instance(org, instance_url)
    definition = rest(org, f"/data-streams/{stream}", "stream_read_failed")
    if definition.get("name") != stream:
        raise Invalid("stream_mismatch")
    connector = definition.get("connectorInfo")
    if not isinstance(connector, dict) or connector.get("connectorType") != "AzureBlob":
        raise Invalid("not_azure_blob")
    details = connector.get("connectorDetails")
    name = details.get("name") if isinstance(details, dict) else None
    if not isinstance(name, str) or not name:
        raise Invalid("connection_name_missing")
    dlo = definition.get("dataLakeObjectInfo")
    selected = field_names(definition.get("sourceFields"), "source_fields_incomplete")
    lake = field_names(dlo.get("fields") if isinstance(dlo, dict) else None, "lake_fields_incomplete")
    settings = discovery_settings(definition.get("advancedAttributes"))
    found = rest(org, f"/connections/{quote(connection_id(org, name), safe='')}/objects/files/fields",
                 "field_discovery_failed", {"advancedAttributes": settings})
    discovered = field_names(found.get("fields"), "discovered_fields_incomplete")

    layers = {label: {"count": len(names), "missing_required": [c for c in required if c not in names]}
              for label, names in (("discovered", discovered), ("source", selected), ("data_lake", lake))}
    drift = {"discovered_not_selected": len(discovered - selected),
             "selected_not_discovered": len(selected - discovered)}
    gap = any(drift.values()) or any(layer["missing_required"] for layer in layers.values())
    return int(gap), {"status": "gap" if gap else "pass", "layers": layers, "header_drift": drift, "note": NOTE}


def main(argv=None):
    try:
        args = parse_args(sys.argv[1:] if argv is None else argv)
        code, report = preflight(args.org, args.instance_url, args.stream, args.require)
    except Invalid as error:
        code, report = 2, {"status": "invalid", "reason": str(error)}
    except Exception:  # a traceback could carry response data
        code, report = 2, {"status": "invalid", "reason": "unexpected_error"}
    print(json.dumps(report, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())

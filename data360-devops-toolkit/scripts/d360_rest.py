#!/usr/bin/env python3
"""Minimal Data 360 Connect REST client (standard library only).

Credentials come from a .env file (./.env, or the path in $D360_ENV_FILE) with one block per org tag:
    D360_<TAG>_INSTANCE_URL, D360_<TAG>_CLIENT_ID, D360_<TAG>_CLIENT_SECRET
using the OAuth 2.0 client-credentials flow (see runbook/rest-auth.md). A token obtained another way (JWT bearer)
can be supplied as D360_<TAG>_ACCESS_TOKEN instead of the client id and secret; it is not refreshed on 401.

Paths are relative to /services/data/<version>/ssot/ unless they start with /services.

    python3 d360_rest.py <TAG> GET data-model-objects --limit 1
    python3 d360_rest.py <TAG> GET data-graphs/metadata
    python3 d360_rest.py <TAG> POST calculated-insights @body.json
    python3 d360_rest.py <TAG> POST calculated-insights @body.json --skip-exists   # "already exists" -> exit 0
    python3 d360_rest.py <TAG> PAGE segments segments          # walk every page; refuses a short read
    python3 d360_rest.py <TAG> SQL "SELECT ssot__Id__c FROM ssot__Individual__dlm LIMIT 5"

Errors are printed as {"_error": <status>, "_detail": ...} and exit 1.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


def load_env(path=None):
    path = path or os.environ.get("D360_ENV_FILE", ".env")
    env = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    env.update({k: v for k, v in os.environ.items() if k.startswith("D360_")})
    return env


class D360:
    def __init__(self, tag, env=None):
        env = env or load_env()
        key = tag.upper()
        self._token = env.get(f"D360_{key}_ACCESS_TOKEN") or None
        self._fixed_token = self._token is not None
        try:
            self.instance = env[f"D360_{key}_INSTANCE_URL"].rstrip("/")
            if not self._fixed_token:
                self._cid = env[f"D360_{key}_CLIENT_ID"]
                self._secret = env[f"D360_{key}_CLIENT_SECRET"]
        except KeyError as missing:
            raise SystemExit(f"no credential block for org tag '{tag}' ({missing} missing)")
        self.tag = tag
        self.api = env.get("D360_API_VERSION", "v66.0")

    def _auth(self):
        if self._fixed_token:
            raise SystemExit(f"D360_{self.tag.upper()}_ACCESS_TOKEN was refused (401); fetch a new token")
        body = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": self._cid,
                                       "client_secret": self._secret}).encode()
        req = urllib.request.Request(f"{self.instance}/services/oauth2/token", data=body, method="POST")
        with urllib.request.urlopen(req, timeout=60) as r:
            self._token = json.load(r)["access_token"]

    def url(self, path):
        if path.startswith("http"):
            return path
        if path.startswith("/services"):
            return self.instance + path
        return f"{self.instance}/services/data/{self.api}/ssot/{path.lstrip('/')}"

    def request(self, method, path, body=None, _retry=True):
        if not self._token:
            self._auth()
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.url(path), data=data, method=method)
        req.add_header("Authorization", f"Bearer {self._token}")
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                raw = r.read()
                return json.loads(raw) if raw else {"_status": r.status}
        except urllib.error.HTTPError as e:
            if e.code == 401 and _retry:
                if self._fixed_token:
                    self._auth()
                self._token = None
                return self.request(method, path, body, _retry=False)
            detail = e.read().decode(errors="replace")
            try:
                detail = json.loads(detail)
            except ValueError:
                pass
            return {"_error": e.code, "_detail": detail}

    def get(self, path):
        return self.request("GET", path)

    def post(self, path, body):
        return self.request("POST", path, body)

    def patch(self, path, body):
        return self.request("PATCH", path, body)

    def put(self, path, body):
        return self.request("PUT", path, body)

    def delete(self, path):
        return self.request("DELETE", path)


def already_exists(resp):
    """True when an error response says the artifact is already there (duplicate create)."""
    if not isinstance(resp, dict) or "_error" not in resp:
        return False
    text = json.dumps(resp.get("_detail")).lower()
    return "already exist" in text or "duplicate" in text


def create_or_skip(client, path, body):
    """POST, treating "already exists" as success. Read the artifact back either way; a skip is not a match."""
    resp = client.post(path, body)
    if already_exists(resp):
        return {"_status": "exists", "_detail": resp.get("_detail")}
    return resp


def run_action(client, kind, name):
    """POST <kind>/<name>/actions/run, e.g. run_action(c, "calculated-insights", "My_CI__cio")."""
    return client.post(f"{kind}/{urllib.parse.quote(name, safe='')}/actions/run", {})


def query_sql(client, sql, row_limit=None, wait=300):
    """POST query-sql and return all rows as lists, or an {"_error": ...} dict.

    Polls query-sql/{queryId} while the query runs and pages query-sql/{queryId}/rows when the first answer
    holds fewer rows than the status declares. Shapes are from the Connect spec (QuerySqlRepresentation).
    """
    body = {"sql": sql}
    if row_limit:
        body["rowLimit"] = int(row_limit)
    resp = client.post("query-sql", body)
    if "_error" in resp:
        return resp
    rows = list(resp.get("data") or [])
    status = resp.get("status") or {}
    qid = status.get("queryId")
    deadline = time.time() + wait
    while qid and status.get("completionStatus") == "Running" and time.time() < deadline:
        time.sleep(2)
        status = client.get(f"query-sql/{qid}")
        if "_error" in status:
            return status
    if status.get("completionStatus") == "Running":
        return {"_error": "timeout", "_detail": f"query {qid} still Running after {wait} s"}
    total = status.get("rowCount")
    if row_limit:
        total = min(total, int(row_limit)) if total is not None else int(row_limit)
    while qid and total is not None and len(rows) < total:
        page = client.get(f"query-sql/{qid}/rows?offset={len(rows)}&rowLimit={min(total - len(rows), 10000)}")
        if "_error" in page:
            return page
        batch = page.get("data") or []
        if not batch:
            return {"_error": "short_read", "_detail": f"{len(rows)} of {total} row(s) served"}
        rows.extend(batch)
    return {"metadata": resp.get("metadata"), "rows": rows}


def unwrap(resp, key=None):
    """Single-record responses come bare, as collection.items, or as a type-named list."""
    if not isinstance(resp, dict) or "_error" in resp:
        return resp
    if key and isinstance(resp.get(key), list) and len(resp[key]) == 1:
        return resp[key][0]
    items = (resp.get("collection") or {}).get("items")
    if isinstance(items, list) and len(items) == 1:
        return items[0]
    lists = [v for v in resp.values() if isinstance(v, list)]
    if len(resp) <= 3 and len(lists) == 1 and len(lists[0]) == 1 and isinstance(lists[0][0], dict):
        return lists[0][0]
    return resp


def paged(client, path, key, page=200, id_field=None):
    """Walk a listing by explicit offset and de-duplicate.

    Returns the rows, or None when the read is short of the declared total or a page fails.
    None means "could not read", never "nothing there".
    """
    sep = "&" if "?" in path else "?"
    rows, seen, offset, total = [], set(), 0, None
    while True:
        resp = client.get(f"{path}{sep}limit={page}&offset={offset}")
        if "_error" in resp:
            return None
        batch = resp.get(key) or []
        total = resp.get("totalSize", total)
        new = 0
        for r in batch:
            ident = r.get(id_field) if id_field else json.dumps(r, sort_keys=True)
            if ident not in seen:
                seen.add(ident)
                rows.append(r)
                new += 1
        if not batch or new == 0:
            break
        offset += len(batch)
        if total is not None and offset >= total:
            break
    if total is not None and len(rows) < total:
        sys.stderr.write(f"warning: {path}: {len(rows)} distinct row(s) served of totalSize {total}; "
                         "treat names absent from this list as unknown, not missing\n")
        return None
    return rows


def main(argv):
    if len(argv) < 3:
        raise SystemExit(__doc__)
    tag, method, path = argv[0], argv[1].upper(), argv[2]
    rest = argv[3:]
    client = D360(tag)
    sys.stderr.write(f"{tag} -> {client.instance}\n")
    if "--limit" in rest:
        i = rest.index("--limit")
        path += ("&" if "?" in path else "?") + f"limit={rest[i + 1]}"
        rest = rest[:i] + rest[i + 2:]
    skip_exists = "--skip-exists" in rest
    rest = [a for a in rest if a != "--skip-exists"]
    if method == "SQL":
        out = query_sql(client, path)
        print(json.dumps(out, indent=2))
        return 1 if "_error" in out else 0
    if method == "PAGE":
        if not rest:
            raise SystemExit("PAGE needs the list key, e.g. PAGE segments segments")
        out = paged(client, path, rest[0])
        if out is None:
            print(json.dumps({"_error": "short_or_failed_read", "_detail": path}))
            return 1
        print(json.dumps(out, indent=2))
        return 0
    body = None
    if rest:
        arg = rest[0]
        body = json.load(open(arg[1:], encoding="utf-8")) if arg.startswith("@") else json.loads(arg)
        if isinstance(body, dict):
            body = {k: v for k, v in body.items() if not k.startswith("_")}
    resp = client.request(method, path, body)
    if skip_exists and method == "POST" and already_exists(resp):
        resp = {"_status": "exists", "_detail": resp.get("_detail")}
    print(json.dumps(resp, indent=2))
    return 1 if isinstance(resp, dict) and "_error" in resp else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Small Data 360 Connect REST client using OAuth client credentials.

Reads D360_<ORG>_INSTANCE_URL, D360_<ORG>_CLIENT_ID and D360_<ORG>_CLIENT_SECRET from a `.env`
one directory above this script. The External Client App needs the client credentials flow
enabled in BOTH its global OAuth settings and its OAuth policy, with a run-as user.

    python3 scripts/d360_client.py <org> GET "search-index?limit=50"
    python3 scripts/d360_client.py <org> POST query-sql '{"sql":"SELECT 1"}'
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "v67.0"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.join(REPO, ".env")


def load_env():
    """Read simple KEY=VALUE lines without expanding secret characters."""
    values = {}
    if not os.path.exists(ENV_FILE):
        return values
    with open(ENV_FILE, encoding="utf-8") as env_file:
        for line in env_file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            values[key.strip()] = value
    return values


class D360:
    def __init__(self, org, api=API):
        if not org or not str(org).strip():
            raise SystemExit("Name the Data 360 org tag explicitly, for example D360('<org>').")
        self.org = str(org).strip()
        self.api = api
        env = load_env()
        prefix = f"D360_{self.org.upper()}_"
        self.instance = env.get(prefix + "INSTANCE_URL", "").rstrip("/")
        self.client_id = env.get(prefix + "CLIENT_ID")
        self.client_secret = env.get(prefix + "CLIENT_SECRET")
        if not all((self.instance, self.client_id, self.client_secret)):
            raise SystemExit(
                f"Missing {prefix}INSTANCE_URL, CLIENT_ID, or CLIENT_SECRET in {ENV_FILE}."
            )
        self._token = None
        self._expires = 0

    def token(self):
        if self._token and time.time() < self._expires:
            return self._token
        payload = urllib.parse.urlencode(
            {
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            }
        ).encode()
        request = urllib.request.Request(
            f"{self.instance}/services/oauth2/token", data=payload, method="POST"
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            body = json.load(response)
        self._token = body["access_token"]
        self._expires = time.time() + max(60, int(body.get("expires_in", 1800)) - 60)
        return self._token

    def url(self, path):
        if path.startswith("http"):
            requested = urllib.parse.urlparse(path)
            expected = urllib.parse.urlparse(self.instance)
            if requested.scheme != "https" or requested.netloc != expected.netloc:
                raise ValueError("Refusing to send a Data 360 token to a different host.")
            return path
        if path.startswith("/services"):
            return self.instance + path
        return f"{self.instance}/services/data/{self.api}/ssot/{path.lstrip('/')}"

    def request(self, method, path, body=None):
        """Return parsed JSON or an `_error` object. Only GET transport failures retry."""
        method = method.upper()
        # Writes get a second attempt only for a 401 token refresh. Transport
        # errors and 5xx responses never retry writes because the server may
        # already have applied them.
        attempts = 3 if method == "GET" else 2
        payload = json.dumps(body).encode() if body is not None else None

        for attempt in range(attempts):
            try:
                token = self.token()
                request = urllib.request.Request(
                    self.url(path),
                    data=payload,
                    method=method,
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Accept": "application/json",
                        "Content-Type": "application/json",
                    },
                )
                with urllib.request.urlopen(request, timeout=180) as response:
                    raw = response.read()
                    return json.loads(raw) if raw.strip() else {"_status": response.status}
            except urllib.error.HTTPError as error:
                detail = error.read().decode(errors="replace")
                if error.code == 401 and attempt == 0:
                    self._token = None
                    continue
                if method == "GET" and error.code in (429, 500, 502, 503, 504):
                    if attempt + 1 < attempts:
                        time.sleep(2**attempt)
                        continue
                return {"_error": error.code, "_url": self.url(path), "_detail": detail[:2000]}
            except (urllib.error.URLError, TimeoutError, OSError) as error:
                if method == "GET" and attempt + 1 < attempts:
                    time.sleep(2**attempt)
                    continue
                return {"_error": "exception", "_url": self.url(path), "_detail": str(error)}
        return {"_error": "exception", "_url": self.url(path), "_detail": "retry budget exhausted"}

    def get(self, path):
        return self.request("GET", path)

    def post(self, path, body=None):
        return self.request("POST", path, body)

    def patch(self, path, body):
        return self.request("PATCH", path, body)

    def put(self, path, body):
        return self.request("PUT", path, body)

    def delete(self, path):
        return self.request("DELETE", path)

    def query_sql(self, sql):
        return self.post("query-sql", {"sql": sql})


def main(argv):
    if len(argv) < 3:
        raise SystemExit(
            "Usage: d360_client.py ORG GET|POST|PATCH|PUT|DELETE PATH [JSON|@FILE]"
        )
    org, method, path = argv[0], argv[1].upper(), argv[2]
    body = None
    if len(argv) > 3:
        argument = argv[3]
        if argument.startswith("@"):
            with open(argument[1:], encoding="utf-8") as body_file:
                body = json.load(body_file)
        else:
            body = json.loads(argument)
    result = D360(org).request(method, path, body)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if isinstance(result, dict) and "_error" in result else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

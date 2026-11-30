#!/usr/bin/env python3
"""Create Salesforce CRM data streams in Data 360 over the Connect API, with Data 360's default naming
(<Object>_<15-character CRM org id>) and the right category.

    export SF_INSTANCE_URL=https://<my-domain>.my.salesforce.com
    export SF_CLIENT_ID=...  SF_CLIENT_SECRET=...      # External Client App, client credentials flow
    # or: export SF_ACCESS_TOKEN=...                   # freshly refreshed token, for a short run
    export CRM_ORG_ID15=00Dxxxxxxxxxxxx                 # 15-character id of the CRM org
    export CRM_CONNECTION_NAME=SalesforceDotCom_00Dxxxxxxxxxxxx

    python3 create_crm_streams.py                 # dry run: what would be created
    python3 create_crm_streams.py --apply Case    # create one stream
    python3 create_crm_streams.py --apply all     # create every missing stream in STREAMS

Fields, types and formats come from the CRM connection itself
(POST /ssot/connections/{id}/objects/{object}/fields), which only lists what the connector permission set
(sfdc_a360_sfcrm_data_extract) can read. A body built from the CRM describe is refused with
"sourceField X does not match the data type in source system".
A fresh client-credentials token is fetched on every run; a copied sf CLI token goes stale.
"""
import html
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("SF_API_VERSION", "v67.0")

# object -> (category, eventDateTimeFieldName or None). Engagement streams need an event time;
# CreatedDate is immutable and always filled. Edit to the objects you actually need.
# A DMO takes the category of its first mapping's source, and a stream's category is fixed at creation: use the
# category the target DMO is documented with (developer.salesforce.com, "<Name> DMO" page), e.g. Opportunity = Other.
STREAMS = {
    "Account": ("Profile", None),
    "Contact": ("Profile", None),
    "Opportunity": ("Other", None),
    "ObjectTerritory2Association": ("Other", None),
    "Case": ("Engagement", "CreatedDate"),
    "Event": ("Engagement", "CreatedDate"),
    "Task": ("Engagement", "CreatedDate"),
    "Order": ("Engagement", "CreatedDate"),
    "Lead": ("Profile", None),
    "RecordType": ("Other", None),
    "DatedConversionRate": ("Other", None),
    "Asset": ("Other", None),
}


def env(name):
    value = os.environ.get(name)
    if not value:
        raise SystemExit(f"Set {name} (see the docstring)")
    return value


def token():
    # Alternative for orgs without a client-credentials app: a freshly refreshed access token for a short run
    # (a token copied from `sf org display` may already be stale).
    if os.environ.get("SF_ACCESS_TOKEN"):
        return os.environ["SF_ACCESS_TOKEN"]
    body = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": env("SF_CLIENT_ID"),
                                   "client_secret": env("SF_CLIENT_SECRET")}).encode()
    with urllib.request.urlopen(BASE + "/services/oauth2/token", data=body, timeout=60) as r:
        return json.load(r)["access_token"]


BASE = env("SF_INSTANCE_URL").rstrip("/")
ORG_SUFFIX = "_" + env("CRM_ORG_ID15")
CONNECTION = env("CRM_CONNECTION_NAME")
TOKEN = token()
CONNECTION_ID = None


def call(path, body=None, method=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + f"/services/data/{API}" + path, data=data,
                                 method=method or ("POST" if data else "GET"),
                                 headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return {"_error": e.code, "body": e.read()[:2000].decode(errors="replace")}


def stream_name(obj):
    """Data 360's own naming for CRM streams: object without __c, cut to 24 characters, plus the org id."""
    return obj.replace("__c", "")[:24] + ORG_SUFFIX


def landing_name(field):
    """CRM field -> data lake field: "__" collapsed to "_"; past 40 characters the "_c" goes and the rest is cut to 40."""
    name = field.replace("__", "_")
    if len(name) > 40:
        name = (name[:-2] if name.endswith("_c") else name)[:40]
    return name


def connector_fields(obj):
    global CONNECTION_ID
    if CONNECTION_ID is None:
        conns = call("/ssot/connections?connectorType=SalesforceDotCom").get("connections", [])
        CONNECTION_ID = next((c["id"] for c in conns if c.get("name") == CONNECTION), None)
        if not CONNECTION_ID:
            raise SystemExit(f"Connection {CONNECTION} not found; names: {[c.get('name') for c in conns]}")
    r = call(f"/ssot/connections/{CONNECTION_ID}/objects/{obj}/fields", {})
    if "_error" in r:
        raise SystemExit(f"{obj}: connection fields failed {r}")
    return r.get("fields", [])


def body_for(obj):
    category, event_field = STREAMS[obj]
    source, landing = [], []
    for f in connector_fields(obj):
        src = {"name": f["name"], "dataType": f["type"]}
        if f.get("format"):
            src["format"] = html.unescape(f["format"])
        source.append(src)
        landing.append({"name": landing_name(f["name"]), "label": f.get("label") or f["name"],
                        "dataType": f["type"], "isPrimaryKey": f["name"] == "Id"})
    name = stream_name(obj)
    dlo = {"label": name, "name": name + "__dll", "category": category, "recordModifiedFieldName": "SystemModstamp",
           "dataspaceInfo": [{"name": os.environ.get("D360_DATASPACE", "default")}],
           "dataLakeFieldInputRepresentations": landing}
    if event_field:
        dlo["eventDateTimeFieldName"] = event_field
    return {
        "name": name,
        "label": name,
        "datasource": CONNECTION,
        "dataAccessMode": "Ingest",
        "advancedAttributes": {},
        "connectorInfo": {"connectorType": "SalesforceDotCom",
                          "connectorDetails": {"name": CONNECTION, "sourceObject": obj}},
        "dataLakeObjectInfo": dlo,
        "sourceFields": source,
        "mappings": [],
        "refreshConfig": {"frequency": {"frequencyType": "BATCH", "hours": [], "refreshDayOfMonth": []},
                          "fullRefreshIntervalDays": "DAYS_10", "isAccelerationEnabled": False,
                          "refreshMode": "UPSERT"},
    }


def main():
    apply = "--apply" in sys.argv
    target = sys.argv[sys.argv.index("--apply") + 1] if apply else None
    objs = list(STREAMS) if not apply or target == "all" else [target]
    for obj in objs:
        current = call(f"/ssot/data-streams/{stream_name(obj)}")
        if "_error" not in current:
            print(f"{obj:32} exists as {stream_name(obj)} ({current.get('status')})")
            continue
        body = body_for(obj)
        print(f"{obj:32} -> {body['name']:30} {body['dataLakeObjectInfo']['category']:10} "
              f"{len(body['sourceFields'])} fields")
        if not apply:
            continue
        r = call("/ssot/data-streams", body)
        if "_error" in r:
            print(f"   FAILED {r['_error']}: {r['body'][:800]}")
            continue
        print(f"   created {r.get('name')} status {r.get('status')}")
        time.sleep(3)
        run = call(f"/ssot/data-streams/{r.get('name')}/actions/run", {})
        print(f"   first run {'started' if run.get('success') else run}")


if __name__ == "__main__":
    main()

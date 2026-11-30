# 02 — Build and deploy (REST recipes)

All calls use API v66.0 against the org instance. Placeholders: `{INSTANCE}`, `{CONNECTION_ID}`
(Website connector id, `1WM...`), `{APP_SOURCE_ID}` (beacon GUID), `{DMO}`, `{MAP}`.

## Auth

Use a client-credentials External Client App and keep a small sourced helper outside the repo
(chmod 600) that exports `D360_TOKEN` and `D360_INSTANCE`. Re-source it before each batch of
calls; tokens and shell env do not survive between agent shell calls reliably.

```bash
curl -s -X POST "$INSTANCE/services/oauth2/token" \
  -d grant_type=client_credentials -d client_id="$CLIENT_ID" -d client_secret="$CLIENT_SECRET"
```

## Sitemap

```python
url = f"{INSTANCE}/services/data/v66.0/ssot/connections/{CONNECTION_ID}/sitemap"
# GET returns {"sitemap": "<HTML-escaped JS>"} -> html.unescape() before saving/diffing
# PUT body: {"sitemap": js}
```

After PUT:
1. GET again and assert the unescaped body equals the local file.
2. Poll the beacon with a cache buster until it contains a string unique to the change:
   `https://cdn.c360a.salesforce.com/beacon/c360a/{APP_SOURCE_ID}/scripts/c360a.min.js?cb=<ts>`
   (usually seconds).
3. Run `node --check` on the file before every PUT.

## Schema

Format (`templates/schema.template.json`): `{"schemas":[{name, label, category: "Engagement"|"Profile",
schemaType: "StreamingApp", fields:[{name, label, dataType, isDataRequired, primaryIndexOrder}]}]}`.
`eventId` is the primary key (`primaryIndexOrder: 1`) on every object.

Upload through the UI: Data Cloud Setup → Websites & Mobile Apps → connector → Schema → Upload.
Additive changes only once streams exist; new fields then appear on the stream automatically.

## Data streams

The connector creates one stream per category (`..._Behavioral_E_<HASH>` for engagement, one
per profile event type). Inspect: `GET /ssot/data-streams/{name}`.

Recreate a profile stream (StreamingApp):

```json
{
  "name": "<Connector>_identity",
  "label": "<Connector> identity",
  "connectorInfo": {
    "connectorType": "StreamingApp",
    "connectorDetails": {"name": "<connection developer name>", "streamingAppType": "WebApp", "events": ["identity"]}
  },
  "dataLakeObjectInfo": {
    "category": "Profile",
    "dataspaceInfo": [{"name": "default"}],
    "recordModifiedFieldName": "dateTime",
    "dataLakeFieldInputRepresentations": [{"name": "eventId", "dataType": "Text", "isPrimaryKey": true}]
  },
  "mappings": [],
  "refreshConfig": {"refreshMode": "PARTIAL_UPDATE", "isAccelerationEnabled": false}
}
```

The platform appends `_<event>_<HASH8>` to the name and pulls the fields from the schema.
Profile streams refresh on a schedule (~hourly); engagement streams are near-real-time.

Delete: `DELETE /ssot/data-streams/{name}?shouldDeleteDataLakeObject=true` (parameter required).

## DMO mappings

```text
GET    /ssot/data-model-object-mappings?dataspace=default&dmoDeveloperName={DMO}
POST   /ssot/data-model-object-mappings?dataspace=default
       {"sourceEntityDeveloperName": "<DLO>__dll", "targetEntityDeveloperName": "{DMO}",
        "fieldMapping": [{"sourceFieldDeveloperName": "...", "targetFieldDeveloperName": "..."}]}
PATCH  /ssot/data-model-object-mappings/{MAP}/field-mappings        (add field mappings)
DELETE /ssot/data-model-object-mappings/{MAP}/field-mappings/{FM}   (remove one)
```

- Query by `dmoDeveloperName`; `dloDeveloperName` alone is rejected.
- Leave `KQ_*` pairs out of create bodies; the platform adds them.
- Engagement DLO columns for per-type fields are prefixed: `articleEngagement_interactionName__c`,
  `websiteEngagement_pageName__c`, etc. Shared fields (`eventType__c`, `dateTime__c`) are not.

Add custom DMO fields: `PATCH /ssot/data-model-objects/{DMO}` with
`{"fields":[{"name": "Specialty", "label": "Specialty", "dataType": "Text", "isPrimaryKey": false}]}`
(no `__c`; additive).

## Teardown / recreate a broken web stream

1. Back up: stream JSON + every mapping JSON for the DLO.
2. Delete the DMO mappings for the DLO.
   - Refused with a 412 / 500 naming an identity-resolution field (e.g.
     `ssot__FormattedE164PhoneNumber__c`)? That DMO field's last source is this mapping. Map the
     same DMO field from another stream temporarily (bridge), retry, then remove the bridge after
     the new mapping exists.
3. `DELETE` the stream with `shouldDeleteDataLakeObject=true`.
4. POST the StreamingApp body above.
5. Recreate the mappings from the backup (rename the source DLO to the new hashed name).
6. Validate with real traffic (`runbook/03`).

## Query (validation)

`POST /ssot/queryv2` with `{"sql": "..."}`. Unquoted column names; read columns from
`SELECT * ... LIMIT 1` metadata first. Treat 503 "no healthy upstream" as retryable, not as
empty data.

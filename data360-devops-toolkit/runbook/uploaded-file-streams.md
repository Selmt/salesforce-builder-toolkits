# Uploaded-file (CSV) streams: category, recreate over REST, delete

Found on a production org, 2026-11-08, with two reference CSVs (a postcode table and a forecast table).

## 1. The UI picks Profile

A CSV uploaded through **Data Streams → New → File Upload** was created with category **Profile** for both files,
although they were reference data. The category cannot be changed after creation, and the first mapping fixes the
DMO's category, so a wrong stream category spreads. Decide the category by what the data is (reference and planning
tables are **Other**) and check it on the stream right after an upload, before any mapping
(`GET /ssot/data-streams/{name}` → `dataLakeObjectInfo.category`).

## 2. Recreate over the same uploaded file, no new upload

The uploaded file stays in Data 360 file storage. A second stream can read it, with the right category, by copying
`advancedAttributes` from the first stream:

```
POST /services/data/v66.0/ssot/data-streams
{
  "name": "<New_Stream>", "label": "<New_Stream>",
  "datastreamType": "CONNECTORSFRAMEWORK",
  "connectorInfo": {"connectorType": "DataConnector", "connectorDetails": {"name": "UploadedFiles"}},
  "sourceFields": [{"name": "<Col>", "dataType": "Text"}, ...],
  "dataLakeObjectInfo": {
    "name": "<New_Stream>__dll", "label": "<New_Stream>", "category": "Other",
    "dataspaceInfo": [{"name": "default"}],
    "dataLakeFieldInputRepresentations": [{"name": "<Col>", "label": "<Col>", "dataType": "Text", "isPrimaryKey": true}, ...]
  },
  "mappings": [{"sourceFieldLabel": "<Col>", "targetFieldName": "<Col>"}, ...],
  "refreshConfig": {"refreshMode": "TOTAL_REPLACE", "frequency": {"frequencyType": "None"}},
  "advancedAttributes": {"fileName": "<file>.csv", "fileType": "CSV", "areHeadersIncludedInFile": true,
                         "delimiter": ",", "parentDirectory": "<from the old stream>",
                         "importDirectory": "<from the old stream>", "driveLibraryId": null}
}
```

Template: `templates/uploaded-file-stream-post.json`. 

- Take the column list from the old stream's `dataLakeObjectInfo.fields`, without `KQ_*`, `DataSource`,
  `DataSourceObject`, `InternalOrganization` and `cdp_sys_SourceVersion`.
- The new stream answered `ACTIVE` with `isDataStreamConfigValid: true`. Start it with
  `POST /ssot/data-streams/{name}/actions/run`; 3,190 rows landed after about 5 minutes, 600 rows after a few minutes.
- To keep the original stream name, delete the old stream first (section 3) and save its GET body beforehand: the
  file location is only readable from the stream. The file was still readable after the old stream and its DLO were
  deleted, and a re-run of the new stream succeeded.
- Save the old stream's GET (`?includeMappings=true`) before deleting it.

## 3. Delete

`DELETE /ssot/data-streams/{name}?shouldDeleteDataLakeObject=true` answered 204 and the stream was gone at the next
read when nothing was mapped. Send it with curl: `sf api request rest --method DELETE` prints
`add "mode":"raw" | "formdata" to your body` and **sends nothing**. A helper that swallowed that message reported
success and a poll then waited 10 minutes for a delete that never happened.

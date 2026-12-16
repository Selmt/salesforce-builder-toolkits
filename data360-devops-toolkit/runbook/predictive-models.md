# Einstein Studio models over Connect REST

No-code predictive models (Einstein Studio / Model Builder) are created and trained through the same Connect
surface as calculated insights and transforms. Keep them in this toolkit. Code Extensions stay in
`../data360-byoc-toolkit/`; that is custom PySpark, not Model Builder.

Proven 2026-11-25 on a sandbox, API v68.0, through the hosted Data 360 MCP (`MachineLearning` family). The
three-step authoring flow is the one Einstein Studio engineers described for another model type. Clustering was the capability
exercised first. Binary classification (`CatBoost`) and batch prediction jobs for both Clustering and
BinaryClassification were then proven end to end (2026-11-25, sandbox, v68.0; §6 to §8). Regression, multiclass and
forecast are in the same enum and were not trained.

The published spec (v68.0, fetched 2026-11-25) lists setup-version create and prediction-job create, and does
**not** list `POST /ssot/machine-learning/model-setups`. That call still succeeds. Do not treat the missing
path as "UI only" (README, conflict 15). `ENDPOINTS.md` is generated from the spec, so it has the same gap.

## 1. Order

1. The feature table is a mapped DMO with data in it. A transform output is mapped only after the transform is
   `ACTIVE` (`GOTCHAS.md`). The MCP authoring note requires at least 400 rows after filters and at least 3
   fields. The 400-row floor for K-Means is also what practitioners hit.
2. Profile the fields (`d360_ml_query_setup_fields`). Pass those field objects through. Do not hand-write
   `min`, `max`, `bucketingStrategy` or category `values`.
3. Create the model-setup container (`d360_ml_model_setup_create`).
4. Create a setup version with `status: "Training"` (`d360_ml_setup_version_create`). That starts training.
   `Draft` plus a later PATCH is the long path; posting `Training` is enough.
5. Poll the setup version until `Published` or `Failed`. The training job id is on the version (`job.id`).
6. Batch scoring is a prediction job definition (`POST /ssot/machine-learning/prediction-job-definitions`,
   `type: "Clustering"` or `"BinaryClassification"`). Proven later the same day, see §7. The spec
   example is `prediction-job-def-post-clustering-request-example`; its ids are samples.

Agree the label with the user before creating. The platform mints the API name from the label
(`Account Activity Clustering` became `Account_Activity_Clustering`) and that name is what later calls use.

## 2. Container

MCP tool `d360_ml_model_setup_create`. REST, as the MCP bound it: `POST /ssot/machine-learning/model-setups`.

```json
{
  "modelSetup": {
    "label": "<Label>",
    "description": "<what the model groups or predicts>",
    "modelType": "Predictive",
    "modelCapability": "Clustering",
    "setupType": "EdcNoCode"
  }
}
```

`modelCapability` values the MCP schema accepts include `BinaryClassification`, `MulticlassClassification`,
`Regression`, `Clustering` and `Forecast`. Only `Clustering` was created here. Unsupervised clustering does
not take an `outcomeDefinition`; the created container came back with `outcomeDefinition.fields` empty and
`goal` null. A supervised model uses `outcomeDefinition.goal` (`Minimize` or `Maximize`) and `fieldNames`,
which this run did not exercise.

Read the container back. Keep `id` (`24s…`) and `name`.

## 3. Field profile

MCP tool `d360_ml_query_setup_fields`. No matching path is in the published spec, so use the MCP tool rather
than inventing a URL.

```json
{
  "setupFieldsResource": {
    "input": {
      "type": "DataModelObject",
      "source": { "name": "<Feature_DMO>__dlm" },
      "dataSpace": { "name": "default" }
    },
    "filterFields": false
  }
}
```

Copy each returned field onto the setup version.

- The row identifier (the account or individual id) is not a feature. Set `ignored: true` and
  `highCardinality: true`, and drop its `values`. The profile returns only a sample of the distinct ids.
- A raw measure and a transform of the same measure (a count and its log, a count and its share) should not
  both train. Set `ignored: true` on the one you are not using.
- Leave `source` off. The profile returned it null, and the standard (non-MMM) create accepted that. MMM is
  different: its `fields[].source` must be the DMO name.

## 4. Setup version and training

MCP tool `d360_ml_setup_version_create`. REST:
`POST /ssot/machine-learning/model-setups/{modelSetupIdOrName}/setup-versions`.

```json
{
  "type": "EdcNoCode",
  "description": "<what this version trains>",
  "fieldSelection": "Manual",
  "status": "Training",
  "sourceSetupVersionNumber": 0,
  "input": {
    "type": "DataModelObject",
    "source": { "name": "<Feature_DMO>__dlm" },
    "dataSpace": { "name": "default" }
  },
  "modelConfiguration": { "algorithmType": "Kmeans" },
  "outcomes": [{ "type": "Clustering" }],
  "fields": [],
  "transformations": []
}
```

`fields` is the profiled list from §3, not an empty array.

Clustering outcome (`CdpMlSetupClusteringOutcomeInputRepresentation`) has two properties: `type` and
`nClusters`. A `name` or `label` on that object is refused
(`Unrecognized field "name" ... known properties: "type", "nClusters"`). Omit `nClusters` to let the platform
choose k; the created version came back with `nClusters: null` and `status: "Training"`. The Model Builder UI
caps K-Means at 10 clusters; that cap
was not re-checked through the API. `Hdbscan` is in the MCP algorithm enum and was not trained.

Poll `d360_ml_setup_version_get` (or `GET` the version URL) until `status` is `Published` or `Failed`. A
K-Means job on a trial org has run for hours and then timed out
(
an open issue), so a long `Training` status is not by itself a failure.

## 5. Not in this run

- `Hdbscan`, regression, multiclass and forecast.
- Whether training SQL is metered. Do not copy a metering claim from another org into this runbook.

## 6. Binary classification (`CatBoost`) (2026-11-25, sandbox, v68.0)

Confirmed end to end. Same flow as §1 to §4 with these differences:

- Container: `"modelCapability": "BinaryClassification"` with an `outcomeDefinition`: the target field and a goal,
  `Maximize` or `Minimize` (`Maximize` for "win"-style outcomes).
- Setup version: `"modelConfiguration": {"algorithmType": "CatBoost"}`.
- Feature hygiene must be leak-free. Exclude every column known only after the decision: stage, status, loss
  reason, closed or won/lost counts. Set `ignored: true` on them and on the row identifier. A model that sees them
  scores near-perfect in training and is useless on open records.

## 7. Configured model and batch prediction job (2026-11-25, sandbox, v68.0)

Confirmed end to end for both `Clustering` and `BinaryClassification`: activate the published model as a
configured model, then `POST /ssot/machine-learning/prediction-job-definitions` (`type` matching the capability).
The job writes its output to a prediction DMO, `<Prediction_DMO>__dlm`, which can be queried and used in the
semantic layer like any other DMO.

## 8. Prediction output DMO schema (2026-11-25, sandbox, v68.0)

**Gotcha: the outcome slots are ordered by probability, not by class.** Binary and multiclass prediction DMOs store
`PredictedOutcome1__c` / `PredictedOutcome1Value__c` and `PredictedOutcome2__c` / `PredictedOutcome2Value__c`
ordered by highest probability first (argmax). Slot 1 is not fixed to the positive class. Any SQL or semantic
formula that needs the positive-class probability must branch:

```sql
CASE WHEN PredictedOutcome1__c = '<positive>' THEN PredictedOutcome1Value__c
     ELSE PredictedOutcome2Value__c END
```

Other columns: `PrimaryObjectPk__c` is the 1:1 join key back to the source entity DMO;
`TopContributor1..3__c` and `TopContributor1..3Impact__c` hold the top three SHAP drivers and their impact.

## 9. Operational notes (sandbox, 2026-11-25, v68.0)

- **`GET /ssot/machine-learning/prediction-job-definitions` keys:** the job state is in `activationStatus`
  (for example `"Active"`), not `status`. The target prediction DMO is in `outputConfig.dataObject.name`.
- **Wiring a prediction DMO into a semantic model:** `PrimaryObjectPk__c` is a 1:1 key back to the source entity
  DMO, so join `<Prediction_DMO>__dlm` to the entity object `ManyToOne` as a leaf (no cycles, no diamonds). Expose the
  positive-class probability as a calculated measure (`UserAgg` / `AggregateFunction`) with the argmax branch from §8:
  `IF([Pred].[Outcome_1] = '<positive>', [Pred].[Outcome_1_Prob], [Pred].[Outcome_2_Prob])`. State in
  `businessPreferences` that prediction measures must not be mixed with sibling fact spokes in one query.

## 10. Accuracy audit, structural leakage, and class imbalance (2026-12-16, sandbox, v68.0)

Never trust headline accuracy alone in Einstein Studio — especially when a binary classification model reports
93%–99% accuracy or 99%+ recall. Run a SQL confusion-matrix and top-contributor audit joining the feature DMO
and prediction DMO (`PrimaryObjectPk__c`) before presenting or activating scores:

1. **Structural / accounting target leakage:** When training per-product propensity models (`Has_<Family>`) on a
   shared wide feature table that includes **both** sibling `Has_*` flags **and** aggregate counts covering the
   target (`Distinct_Product_Count`, `Installed_Product_Count`), gradient-boosted trees (`CatBoost` / `XGBoost`)
   reconstruct the target by simple arithmetic (`Distinct_Product_Count` minus the other flags) and hit 99%+
   recall. **Fix:** set `ignored: true` on any aggregate count that includes the target product before training.
2. **Source-org / catalog-silo leakage:** In multi-org Data 360 setups where regional CRMs use different product
   codes, leaving `Source_Org_Footprint` (or source org ID) as an active feature causes `TopContributor1__c` to
   be dominated by org identity — the model predicts *which CRM the record came from* rather than customer
   demand. **Fix:** set `ignored: true` on org-footprint identifiers for cross-sell propensity models.
3. **Class imbalance inflation:** On rare positive classes (0.6%–3% positive rate), a trivial all-negative
   classifier already achieves 97%–99.4% accuracy. Always report **positive rate**, **naive baseline accuracy**,
   **precision**, **recall**, **F1**, and **mean positive probability on actual positives vs. negatives** rather
   than raw accuracy alone.
4. **Retraining v2 on an existing setup:** Pass `"sourceSetupVersionNumber": <count_of_existing_versions>` (not
   `0`) to `POST /ssot/machine-learning/model-setups/{id}/setup-versions` to train a clean v2 version in place
   without deleting the model setup container.
5. **Apex consumption gotcha (`ConnectApi.CdpQuery.queryAnsiSqlV2`):** String fields (such as product family
   labels containing `&`) can come back HTML-escaped (`&amp;`), and numeric zero values on DECIMAL/Number columns
   return in scientific notation (`0E-18`). Parse integers via `Decimal.valueOf(val).intValue()` rather than
   splitting on `.`, and unescape `&amp;` before rendering in LWC.

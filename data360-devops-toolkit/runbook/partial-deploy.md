# Partial (selective) deploys

Redeploying a named handful of Data 360 artifacts from one org to another without touching anything else. Proven
August 2026 between a development sandbox and preprod.

## 1. The scoping guarantee

When a run is given an explicit list (a preset with `"only_listed": true`, or ad-hoc `--roots kind:name,...`), it
writes **only those artifacts**. Every dependency the crawl reaches is read and diffed so the operator sees it, but is
never written; the plan shows it as `FILTERED`. If a listed artifact needs an out-of-scope dependency the target does
not have, the run **stops before writing anything** and names it. Add it to the list or create it first. An explicit
opt-in (`--with-deps`) turns the guarantee off.

This is what keeps a stray drifted DMO or mapping that the crawl notices from being deployed just because a listed
segment referenced it.

## 2. Type every component before touching it

Tickets name components by business label. Read the org; do not trust the label.

| Ticket says | Real kind | Confirm |
|---|---|---|
| "Calculated insight X" | `ci:<apiName>__cio` | diff both orgs for kind `ci` |
| "Segment X" | `segment:<apiName>` | diff kind `segment` |
| "Transform X" | `transform:<name>` | diff kind `transform` |

Two real traps: four components described as calculated insights were market segments; and two CIs differing only in
underscores and abbreviation (`Individual_Unified_Account_Attrs__cio` versus `Individual_UnifiedAccount_Attributes__cio`)
were different objects. Copy exact developer names.

## 3. Write an explicit preset, roots only

Template: `templates/preset.json`. Rules:

- `"only_listed": true`.
- A `description` saying why each root is in and what is deliberately excluded.
- List a shared dependency first (the CI that four segments filter on); the resolver orders it anyway.
- Leave `not_migrated` empty for a targeted ticket; it is for mirror deploys that must account for every difference.

## 4. What happens per kind

| Kind | Target state | Action |
|---|---|---|
| CI | missing | `POST /ssot/calculated-insights`. Only the SQL travels; dimensions and measures are derived; the create fires the first run. Verify on `lastRunStatus`, not existence |
| CI | SQL drifted | Delete + create (destructive, behind an explicit flag). Keep the source's `queryDialect` (DCSQL or default) on the recreate; see `calculated-insights-sql.md` §3. Normalise comments and `OUTER JOIN` before deciding it drifted: five CIs that differed only by a header comment or `LEFT OUTER JOIN` were otherwise recreated, and the delete failed with `DELETE_FAILED` because of live dependents |
| Segment | criteria/label/lookback drifted | `PATCH /ssot/segments/{segmentApiName}` in place (keeps `marketSegmentId`) |
| Transform | logic drifted | `PUT /ssot/data-transforms/{name}`: replaces the whole node graph (not a merge). Inputs must exist and be ACTIVE |
| Data graph | shape drifted | Delete + create (no documented in-place edit in Oct 2026); see `data-graphs.md` §6 |
| Data stream | missing formula field | Additive `PATCH /ssot/data-streams/{name}` with `{transformationFormula, targetFieldName, targetFieldReturntype}`. The landing column and DLO column follow. A changed existing formula is refused (`Could not Patch the dataStream`); a new ingested column lands unbound over REST |
| DMO mapping | missing pair | `PATCH .../field-mappings/{fieldMap}` (merge); see `field-fidelity-and-key-qualifiers.md` |

## 5. Segment PATCH versus recreate

PATCH carries `displayName`, `description`, `includeCriteria`, `excludeCriteria`, `lookbackPeriod` in place and keeps
the `marketSegmentId` and every Flow and activation binding. Send the full create body minus `developerName` and
`additionalMetadata` (the two a PATCH rejects). It must still carry `segmentType` and `segmentOnApiName`; without
`segmentType` it is refused with `ENTITY_SAVE_ERROR "Set the segmentType to Dbt or Lookalike"`. HTML-decode criteria
first. Template: `templates/segment-patch.json`.

Delete + recreate is reserved for what PATCH cannot do: a `publishInterval` standard↔rapid flip, a `segmentOnApiName`
re-point, a `segmentType` change. Back up first; restore the old definition if the new one is rejected.

After a PATCH the segment reads `PROCESSING` → `COUNTING` → `ACTIVE` for a few minutes. Do **not** run a "repair
unhealthy" step on it: for a UI segment that means delete + recreate, a new `marketSegmentId`, and orphaned bindings.

If the client-credentials user is refused a segment PATCH with `EXTERNAL_RESOURCE_FORBIDDEN`, retry through an `sf`
CLI session whose instance URL matches the target (resolved by URL, not alias). Fail closed otherwise; never fall back
to a delete.

A nested entry segment whose inner segments never published is refused with
`include_criteria_invalid_inner_segment_no_publish`. Publish each inner segment
(`POST /ssot/segments/{marketSegmentId}/actions/publish`), wait for a terminal publish state, retry the same create.

## 6. Dry run, apply, verify

1. Dry run and read every `MANUAL`, `BLOCKED` and `UNKNOWN` line.
2. Apply with `--update-drifted` (authorises the in-place PATCH and PUT) and `--confirm-target-url`.
3. Verify from the target by independent reads, not by exit code. For the example ticket, success meant: the CI exists
   with `lastRunStatus=SUCCESS`; the transform is ACTIVE, ran successfully and its node graph matches; every segment is
   ACTIVE, its criteria match the source, and **its `marketSegmentId` is unchanged from before the run**.
4. Never "start clean" against a shared preprod or production org. Recovery is forward: fix the cause and re-run.

## 7. Re-pointing a mapped DMO field to a different source column

There is no in-place "change source" on the Connect API. `PATCH .../field-mappings/{fm}` answers 200 and silently
does nothing when the target field is already mapped. The pair must be deleted and re-added, and the delete is gated
by everything that traverses the field. Proven August 2026 (the Data Cloud UI can do this in one click on the
field-mapping canvas, but not headlessly).

Teardown order, each step unblocking the next:

1. Segments whose criteria traverse a join on the field: PATCH the branch out; wait for ACTIVE.
2. DMO relationships joining on the field (`412 DEPENDENCY_EXISTS` until step 1): `DELETE
   .../data-model-objects/relationships/{name}`.
3. CIs selecting the field: `DELETE` → `400 DELETE_FAILED` until their consumers go:
4. Data graphs consuming those CIs: clear their consumers (flow versions, CMS content), then delete (see
   `data-graphs.md`).
5. The `KQ_<field>` field-mapping, **then** the base field-mapping. The base delete answers `412
   MATCH_PRECONDITION_FAILED "referenced in other features"` for as long as the `KQ_` companion is mapped; the "other
   feature" is the companion itself.
6. PATCH the new pair. The `KQ_` companion pair re-derives by itself within seconds.

Rebuild in reverse: CI (wait ACTIVE) → data graph (wait Ready) → relationship → restore segment criteria and publish
→ redeploy flow versions. Back up every definition before the first delete.

## 8. Segment-triggered journey flows

Journey flows (`ProcessType=AutoLaunchedFlow`, `start.triggerType=Segment`) are not Data 360 artifacts. Move them with
the Metadata API:

```bash
sf project retrieve start -m "Flow:<Flow_Api_Name>" -o <SOURCE_ALIAS>
# edit org-local ids in the .flow-meta.xml (below)
sf project deploy start  -m "Flow:<Flow_Api_Name>" -o <TARGET_ALIAS>
```

References by API name (data graph, CIs, CMS content `urlName`) are portable, provided the prerequisites exist in the
target. Org-local values to remap: the entry segment id in `start.segment` (key prefix `1sg`), and in every
`sendEmailMessage` the `senderId` (`35a`) and `contentId` (`marketing--...sfdc_cms__email--MC...`). Map segment ids by
`SELECT Id, Name FROM MarketSegment WHERE Name = '<name>'` in each org; beware near-duplicate names. Scan before
deploying:

```bash
grep -nE '1sg[A-Za-z0-9]{12,15}|35a[A-Za-z0-9]{12,15}|marketing--|contentId|senderId' <flow>.flow-meta.xml
```

`<status>Active</status>` activates on deploy, which succeeds only if the target entry segment is published. Do not
flip activation state as part of a sync by default; orgs often differ in activation deliberately. Verify the readback
binds target ids via Tooling: `SELECT Id, Metadata FROM Flow WHERE MasterLabel = '<label>' ORDER BY VersionNumber DESC
LIMIT 1`, then read `Metadata.start.segment` and `Metadata.start.dataGraph`.

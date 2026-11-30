# Teardown and wipe

Returning a **rehearsal** org to a clean state so a deployment can be re-tested from empty, or removing a scoped set
of artifacts. Learned August–October 2026 over many passes on a QA sandbox and a scoped teardown on a shared sandbox.

A teardown is destructive with no undo. It is never part of a production release procedure. If "start clean" looks
like the answer on a shared or production org, escalate instead.

## 1. Policy: Connect API only

Since August 2026 the teardown deletes through `/ssot/*` and nowhere else:

| Route | Status |
|---|---|
| Destructive Metadata API deploy over `ObjectSourceTargetMap`, `DataSrcDataModelFieldMap`, `DataStreamTemplate`, `DataPackageKitObject`, `DataPackageKitDefinition`, `DataSourceBundleDefinition`, `DataSourceObject`, `MktDataTranObject`, `DataStreamDefinition` | manifest may be **written** for a person to review, never **sent** by the tool |
| `sf data delete record -s DataStream -i <Id>` | row may be **looked up and named**, never deleted |
| Tooling API PATCH on a `FlowDefinition` | flow **named** for the operator, never patched |

Why: deleting a stream's metadata chain does not delete the landing object under it. What remains is an INACTIVE row
that no listing serves, that will not delete, and whose developer name stays reserved; one such object blocked a data
kit deploy for days. The operator instruction behind the policy: never touch the sObjects; it locks the solution.

Reads are fine and are the point: `sf org list metadata` and `sf data query` let the teardown see residue it may not
remove. Report residue as residue, not as failure. Put the gate in the one function that shells out, with reads
whitelisted, so a new call site cannot bypass it.

Metadata API remains the right tool for retrieve and packaging. The two human-run destructive-deploy exceptions are
recorded in the README under "Conflicting guidance".

## 2. Protected orgs

- Keep a denylist **in code** (a file may only add to it). A missing file must not disarm the guard: an exclusion list
  that goes missing excludes nothing, but a denylist that goes missing protects nothing.
- Check both the alias and the resolved host, matching on host segments (so a short alias like `qa` cannot refuse an
  unrelated host that merely contains those letters). A second alias for the same org is caught by host.
- Refuse plan-only runs against a protected org too; a plan that succeeds invites the apply after it.
- Print `DELETING FROM <alias> -- https://<host>` on the line before the first delete.

## 3. Tier order

Delete the top-level consumer, never the machinery underneath it: the data graph, not the transform behind it; the
identity resolution ruleset, not the `Unified*` DMOs it produces. Order that worked:

```
 1. activations
 2. segments
 3. data graphs
 4. calculated insights (leaf CIs first, about 8 s apart)
 5. identity resolution rulesets            (Unified* DMOs cascade with the ruleset)
 6. wait: segment membership DMOs draining
 7. segment membership DMOs still standing  (they do NOT cascade with their segments)
 8. relationships created by this deployment
 9. DMO mappings that are not the last one on their DMO
10. DMOs (custom, plus any DMO holding the last mapping to a landing object being removed)
11. transforms                              (after mappings and DMOs: a mapping on a transform's output holds it)
12. transform-output DLOs
13. data streams  (?shouldDeleteDataLakeObject=true)
14. landing objects stranded by a stream delete
15. data kits     (DELETE /ssot/data-kits/{kit}, after backing up the manifest)
16. connections   (DELETE by id, after their streams have finished going)
```

Segment membership DMOs: identify them by the platform's own `category == "Segment_Membership_Category"`, not by the
`_SM_<epoch>` / `_SMH_<epoch>` name shape (40-character truncation destroyed one suffix). With every segment gone,
six such tables still stood and kept the ruleset in `DELETE_FAILED` with
`MATCH_AND_RECONCILIATION_DELETE_DMO_IN_USE: UnifiedLink...__dlm`. Asked directly, all were accepted.

The order of the bottom half cannot be measured from the org. The only dependency oracle,
`GET /ssot/data-kits/<any>/components/<name>/dependencies?componentType=<type>`, covers identity resolution, CIs, data
graphs and segments; for `DataModelObject` it answers "no Service registered for type", for `DataLakeObject` a 500, for
`DataTransform` 200-and-empty for any input. A kit's stored publishing sequence records `isAutoSequence: false`, and
the Tooling API's `MetadataComponentDependency` holds no Data Cloud rows. So the order file (below) says per tier
whether its position was measured or is operator knowledge. The `IdentityResolution` dependency calls took 154 s and
8 s on the same org on the same day; cache them.

## 4. The DMO-first rule

A landing object will not delete while a mapping points at it. When that mapping is the **last** one on its DMO, the
mapping will not delete either:

```
INTERNAL_ERROR "Cannot delete the ObjectSourceTargetMap as there are DMO fields being used."
HTTP 500  <dmo> DMO is mapped to only one DLO <dlo>. So cannot be removed
HTTP 412  Data Lake Object <dlo> is referenced elsewhere in Salesforce. Remove the usage and try again.
```

Attacked from the mapping side it is a closed loop; retrying never opens it. The way out, proven in the UI and over
REST:

1. Delete the **DMO**. It removes its own mappings on the way down.
2. Delete the **DLO**, now unmapped.
3. Delete the **data stream**.

The test is not "does this DMO have more than one mapping" but "will any mapping still stand on this DMO when the
wipe is done". Deleting n−1 of n mappings succeeds and the nth is then the last, so count the mappings that are
**going**, not the ones that exist.

**Standard `ssot__` DMOs accept this.** `ssot__Account__dlm` refused three times with `MATCH_PRECONDITION_FAILED` and
then answered 204; deleting `ssot__Product__dlm` released a landing object written off as stranded forever. For a
standard DMO the delete releases the association; the object definition remains available. Ask for the DMO whether or
not it is package-owned and let the refusal be the verdict. Out-of-the-box **relationships** are the only thing
"platform-owned" really applies to.

**But only name a standard DMO when your teardown owns its last mapping and nothing else uses it.** On a shared org
standard DMOs carry mappings from unrelated sources (CRM connector mappings, other streams), platform-standard inbound
relationships, and Salesforce-shipped semantic models whose data objects read their fields. There, keep the DMO and
free your landing object another way:

- give the DMO field a second source (a holder DLO or a re-keyed transform output), then delete your mapping; or
- re-key the mapping onto a different DLO.

A mapping delete refused with `500 INTERNAL_ERROR "<field name>"` means a consumer (for example a semantic-model data
object) reads a DMO field only that mapping feeds. Never enumerate the standard model and ask for all of it: one plan
proposed deleting 25 installed-kit streams and 24 standard DMOs no migration artifact fed, and only a person reading
the order file stopped it.

**A kept DMO keeps its place, not its mappings.** If an excluded connection shares a standard DMO with artifacts being
removed, judge each mapping on that DMO individually. Skipping the whole DMO silently disabled three tiers below it
(mapping kept → DLO refused → stream refused, none reported as a failure).

**A DMO left standing breaks its stream.** The stream goes `DELETING` and settles on `ERROR`; five of 38 streams in one
org ended there, all traced to a DMO left standing.

## 5. Asynchronous deletes and the settle

- **A refusal describes the instant, not the artifact.** Deletes settle after the pass that asked. A loop that stops
  on "a pass that changed nothing means stuck" measures the org when its own work has least effect. Three artifacts
  written off as permanently stuck each went on a single later attempt.
- Settle only after a pass that **accepted** something. A pass of pure synchronous refusals cannot change by waiting;
  re-plan at once. (Two 240 s settles had been spent on 129 identical refusals.)
- After the pass loop, run a final sweep: settle, re-plan, ask once more for everything still standing, repeat while
  the org shrinks. Report only what refuses after the settle, as "refused again after the settle", never "stuck".
- **204 is an acknowledgement.** A stream delete answers 204, SOQL shows `DataStreamStatus = DELETING` for one to three
  minutes, and the row can revert to `ERROR` with stream and DLO intact. Something still holds the DLO. Only SOQL after
  a settle settles it; the Connect API went on serving one deleted stream for minutes.
- **404 can be a completion** on the same endpoint. Only a read-back after a settle is evidence.
- **Do not re-issue a delete against a stream in `DELETING`.** Platform logs showed about forty inbound deletes against one
  such stream over two days, most answering `Success` while changing nothing; a platform housekeeping job (background
  context, no caller) eventually cleared it. Ask once, then poll.
- Other reports confirm both rules. Deletes are asynchronous: a DLO stuck "submitted for deletion" blocked creating a
  stream of the same name,
  so a rebuild that reuses names must wait until the old landing object reads absent. Order matters: `Failed to
  delete DMO ... mapped to DataStream` was reported when a DMO was deleted while a stream still mapped into it.
- `MATCH_PRECONDITION_FAILED` (412) is not always a consumer you can delete. On a standard knowledge DMO it was caused
  by leftover records of deleted search indexes and needed a backend cleanup by Salesforce. If a 412
  survives the settle with no consumer in any listing, and a search index ever used the DMO, open a support case.
- Bulk delete in the UI can show an error when there are no dependencies(opened 2026-10-16). Read the
  objects back before believing the error.
- Classify refusals: terminal (never retry, report as expected: `DataLakeObject is Delete Locked`, package-kit streams
  `CANNOT_DELETE_ENTITY`), transient (retry after settle), already gone (`ITEM_NOT_FOUND "DLO not found ..."` on a
  mapping whose DLO is gone; `Data Graph not found` right after an accepted delete).

## 6. Things no tier can see

- **Flows hold DMOs.** A landing object refused `DEPENDENCY_EXISTS` with every Data Cloud tier empty; a
  Data-Cloud-triggered Flow read its DMO. Flows, Apex and report types are outside every `/ssot/` listing. On
  `DEPENDENCY_EXISTS` with the tiers empty, retrieve flows and grep for the DMO name, then delete the DMO (DMO first
  again). In production such a flow is usually deliberate; stop and ask.
- **Data space filters hold DLOs.** A DLO that is a filtered member of a data space refuses deletion with an ordinary
  dependency error naming no space. Clear the filter, drop the membership (`DELETE .../members`, max 10 names, verdict
  per item in `results[].success`, `DATA_SPACE_MEMBER_REFERENTIAL_INTEGRITY_VIOLATION` when refused), then delete.
- **Stranded landing objects.** A stream delete with `shouldDeleteDataLakeObject=true` can be refused as a whole; re-
  issuing with `false` removes the stream and strands the DLO, which still references the data source object, so the
  connection then refuses with `This data source is referenced elsewhere in Salesforce`. Plan orphaned DLOs as a final
  tier every pass, identified by which stream (if any) produces them, never by name.
- **Connections disappear with their last stream** (observed for org-built Ingestion API connections, Aug 2026;
  inferred, not proved). A connection count is only evidence after the streams have gone.

## 7. Listings during a teardown

Every listing defect in `GOTCHAS.md` applies, and they fail toward deleting less (residue survives) or toward deleting
the wrong thing:

- Take DLO population as the union of `metadata-entities?entityType=DataLakeObject` and a page-walked
  `data-lake-objects`.
- Take DMO population from Tooling SOQL `MktDataModelObject`, not from `metadata-entities` (serves mapped DMOs only).
- Consumer listings use different identifier fields: `segments` and `calculated-insights` name rows with `apiName`,
  `data-graphs/metadata` with `developerName`, `data-transforms` with `name`. A helper that read `name` for all four
  planned 8 of 50 consumers and reported the number without warning; the omission caused 129 downstream refusals.
- A tier that serves rows but names none is a failure, not an empty tier. An incomplete read stops the plan.

## 8. Scope the plan

A plan built over the whole org and then reduced by exclusions is slow (97–145 s per build, paid five or more times per
run) and dangerous (it proposes installed-kit and platform objects). Scope it to what the deployment created: by
`CreatedDate` against the deploy window, or by the deploy manifest, with the whole-org sweep behind an explicit flag.
`CreatedDate` also separates kit-created `*_Home` streams from an installed product kit's identically named ones.

Exclusions (connections and everything under them that must survive) are matched by **name at the point of deletion**,
not only in the plan, because the org moves during a run (a connection was rebuilt by hand three times in one afternoon
and its streams re-minted). Normalise the three spellings of one artifact (SOQL label `My Stream-Events_1A2B`, API
name `My_Stream_Events_1A2B`, DLO `My_Stream_Events_1A2B__dll`) by dropping non-alphanumerics and lowercasing.

## 9. The order file

The teardown counterpart of the selection file: a reviewable, editable list of tiers and artifacts. Template:
`templates/teardown-order.txt`.

- Position in the file is what runs. Cut a block to move a tier; `[ ]` or delete a line to spare an artifact.
- A line the parser cannot read stops the run, naming the line; it is never skipped.
- A destructive run requires an order file; an explicit escape hatch uses the default order and says so.
- The plan is fingerprinted when the file is generated and re-checked at execution; a stale file is refused. Tiers
  whose membership changes by design (orphaned DLOs, draining membership tables) are excluded from the fingerprint.
- The org is the truth about what exists; the file is the truth about what may be deleted. Nothing is deleted because
  the file said it was there.
- Back up each artifact's definition before deleting it, and make the run write its report incrementally: an
  interrupted run otherwise loses its findings.

## 10. Connections and kits at the bottom

- `DELETE ssot/connections/<name>` answers `400 Entity ID Not Valid`; use the 18-character `id` from the listing.
- Connection delete answers `DEPENDENCY_EXISTS` for a minute or two after its streams' deletes return; retry with a
  pause.
- Kits: see `hybrid-route-and-data-kits.md` §6. Deleting a kit definition does not remove what it instantiated.

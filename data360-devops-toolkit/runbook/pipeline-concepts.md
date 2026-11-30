# Pipeline concepts for org-to-org Data 360 deployment

The ideas below made a REST-based Data 360 deploy pipeline trustworthy across a development sandbox, preprod, QA and
production between July and October 2026. They are independent of any particular script. If you build or review a
pipeline, check it against each section.

## 1. Roots versus dependencies

Two lists, never conflated:

- **Roots** — what a person asked to move: a segment, a calculated insight, a data graph, a transform.
- **Dependencies** — everything the roots stand on: DMOs, mappings, relationships, landing objects, streams,
  connections, identity resolution, key qualifiers.

Name the roots; derive the dependencies by crawling the **source** org's live definitions. One named segment
typically expands to about twenty artifacts. Nobody should ever hand-list dependencies, because a hand list is
always one short.

Edges to derive, per kind (the ones that were missed and caused failures are marked):

| Artifact | Depends on |
|---|---|
| Data stream | its connection |
| Landing object (DLO) | the stream that produces it, or the transform whose output it is |
| Transform | its input DLOs; its output DLO must exist before it runs |
| DMO mapping | the DLO and the DMO; mappings onto a transform output come after the transform is ACTIVE |
| Relationship | both DMOs (and the fields) |
| Identity resolution ruleset | **every object named in `matchRules[].criteria[].entityName/fieldName`, `reconciliationRules[].entityName` and `reconciliationRules[].sources[].name`** (missed in Aug 2026: the ruleset landed at step 66 of 306, ahead of its own inputs). Do not link `unifiedDmoName`/`linkDmoName`; the ruleset builds them |
| Calculated insight | every DMO and CI its SQL selects, including `KQ_` columns |
| Data graph | every node `name`, including `CALCULATED` nodes (**CIs come before graphs**) |
| Segment | `segmentOnApiName` and every DMO inside `includeCriteria`/`excludeCriteria`, nested inner segments |

**A rank cannot order a node that has no edges.** Use a topological sort over derived edges (Kahn's algorithm) and
use a kind order only as a tie-break between steps that are ready at the same time. If a step runs too early and its
recorded `depends_on` is empty, the fix is a missing edge handler, never a higher rank.

Tie-break kind order that matched every real edge:

```
connection → data_stream → dlo → transform → dmo → dmo_mapping → dmo_relationship
→ key_qualifier → identity_resolution → ci → datagraph → segment
```

Within mappings, replay in the **source's creation order**: a DMO's category is fixed by its first mapping, so the
wrong order produces a correctly mapped object of the wrong category.

## 2. Four ways to choose what moves

| You want | Mechanism | Notes |
|---|---|---|
| Whatever differs right now | `select` (diff both orgs, write a checklist) | Compare the kinds where change originates: CIs, data graphs, segments, transforms, data streams. Everything else arrives as a dependency |
| A set that ships repeatedly | A **preset**: small JSON file of roots, committed to git | A preset is a snapshot of what differed when saved; next week it deploys the same names, not next week's delta |
| One or two specific things | `--roots kind:name,...` | Exactly those plus dependencies, or list-only (see `partial-deploy.md`) |
| Every artifact of a kind | `--all-kinds segment` | Whole kind from the source |

Preset shape: `templates/preset.json`. Set `"only_listed": true` for a targeted ticket so the preset deploys only its
roots.

## 3. The selection file

A plain-text checklist that is the contract between "what differs" and "what ships", attachable to a change ticket.
Template: `templates/selection-file.txt`.

Three tiers, deliberately:

- `[x] CREATE` — pre-ticked. Creating what the target lacks is the ordinary, safe case.
- `[ ] UPDATE` / `[ ] RECREATE` — listed but unticked. Changing something that exists is opted into by hand. Ticking
  a RECREATE reports the drift; it never deletes. Destructive recreate is reachable only by an explicit flag.
- Below the fold — no checkbox. Things the pipeline cannot do here (manual prerequisites, standard-object schema
  drift), shown so the operator knows they exist.

Two safeguards, both proven (Aug 2026):

- **Only ticked lines are written.** A file with one ticked create and nine drifted artifacts applied the create and
  left all nine untouched.
- **A stale file is refused.** The header carries a fingerprint of the target over the kinds the plan covered. If the
  target moved since, the apply stops with exit 1 and nothing written, unless the operator forces it.

## 4. Dry run, then apply, bound to a URL

- Every command defaults to a dry run. Writing needs `--apply`. Given both `--dry-run` and `--apply`, the cautious
  one wins.
- Applying without `--yes` asks the operator to type the target name back; no terminal and no `--yes` aborts.
- `--confirm-target-url https://<target-host>` refuses the run if the target alias now resolves to another host. A
  stored command cannot then write to a different org after someone edits `.env`.
- Resolve orgs from explicit credential blocks (`D360_<TAG>_*`), never from a CLI default. In one project the CLI
  default pointed at the read-only source, so any `sf project deploy` without `-o` deployed into the source. Leave
  the CLI default empty and always pass `-o`.

## 5. How one artifact is decided

```
in target? ── no ──► creatable by API? ── yes ► CREATE
   │                         └── no ──────────► MANUAL (listed as a prerequisite)
   yes
   │
same as source? ── yes ► healthy? ── yes ► SKIP
   │                        └── no ─────► RUN   (needs --repair-unhealthy)
   no
   │
changeable in place? ── yes ► UPDATE (needs --update-drifted)
           └── no ─────────► DRIFT  (reported for a decision)
```

- **Drift** is a stale definition. Repair by pushing the definition in place (`--update-drifted`), never
  destructively.
- **Unhealthy** is a runtime condition: a CI or transform that never ran, a segment in ERROR. Repair by running it.
  The one exception: a UI segment in ERROR may be delete-and-recreated, which mints a new `marketSegmentId` and breaks
  flow and activation bindings. That is why the repair flag must be read before it is used.

**Blocked is not the same as sequenced.** A prerequisite blocks only when this run will not satisfy it:

| The prerequisite is | Verdict |
|---|---|
| An earlier actionable step of this plan | sequenced |
| Manual and absent | blocked |
| Unreadable | blocked (absence is never assumed) |
| Present but drifted or unhealthy | satisfied (a dependency is satisfied when it exists) |
| Itself blocked | blocked, naming the root cause |

On a freshly wiped target this changed 104 BLOCKED lines into 12, all traceable to two real manual items.

A plan decided against the org as it was before the run reports "N blocked" on chains deeper than one link. Re-plan
and re-apply until a pass makes no progress (`--converge`), and print `STALLED` if a pass changes nothing.

## 6. The readiness barrier

Data 360 accepts a write and works on it afterwards. A transform posted the instant its stream's POST returned came
back `INVALID_INPUT: Some Data Lake Objects names do not exist` for an object that stream created seconds later.

Between dependent steps, wait for what **this run** created to exist, with a bounded shared budget (about 180 s).
"Exists" is per kind and is never "ACTIVE":

- Data stream: reads back. File-upload streams rest at INACTIVE until a CSV is uploaded; waiting for ACTIVE never
  returns. This was observed on kit-deployed streams; an engineer said the Connect API should never create one as
  INACTIVE, so
  re-check the resting state of REST-created file streams rather than assume either way.
- DMO mapping: the DLO→DMO pair appears among the DMO's mappings, any status (POST answers `CREATING`).
- Identity resolution: the ruleset reads back. Never wait on its `Unified*` DMOs.
- CI, transform: reads back. Neither has run at creation.

Poll with fresh reads: a client-side cache that only a write invalidates makes every poll return its first answer.

## 7. Verify by reading back

Nothing is reported done that was not read back and compared. A 200 that cannot be confirmed is **unconfirmed** and
forces a non-zero exit. Long-running artifacts (transforms, CIs) that are still processing at the end of the run are
reported in flight and do not spoil exit 0; re-run later to see how they ended.

Exit codes that worked: `0` everything asked for landed; `1` something failed or could not be confirmed; `2` halted
at the manual-prerequisite gate, nothing written.

Run every new check against the **source** org as well. If the source also reports something missing, the check is
broken. This caught broken paging, the wrong relationship endpoint, a wrong response shape and a truncated listing,
each of which had produced confident wrong answers.

## 8. Names and ids the platform mints

**Names the target chooses must be followed.** `POST ssot/data-streams` for an Ingestion API or streaming stream
ignores the name it is sent and keeps the base, replacing the trailing hex (`Web_Engagement_Events_CCCC3333` arrives
as `Web_Engagement_Events_DDDD4444`). Landing object names are truncated to 40 characters before `__dll`, and each
stream also owns a `PR_` problem-record object. Data graph field `devName`s carry a random suffix.

- Match a stream on its natural key (connector type, connection, source object). Ingestion API streams declare no
  source object, so fall back to: same base name, exactly one candidate, same connection, and at least 95% of the
  target stream's fields present in the source's. Measured: true pairs score 0.98–1.00, the best wrong pair 0.89.
- Never reconstruct a landing object's name from the stream name. Read it from the target stream's own row.
- Apply the translation at every call site that looks a name up. One resolved in the route decision did not travel
  to the mapping expander, and nine mappings silently reported "none of its source objects exist".
- A base-name match is a candidate, not a verdict. If connection or field shape disagree, refuse and treat the
  artifact as new, but print the refusal reason distinctly ("listing short-read" versus "different
  connection/fields") so nobody confirms a duplicate create.

**Ids the target chooses must never be sent.** References cross orgs by name. Segment reads carry `segmentOnId`,
`marketSegmentId`, `marketSegmentDefinitionId`, `createdBy.id`, `lastModifiedBy.id`; none is sent. Identity resolution
`rulesetId` is a portable short name, not a record id. Check write bodies for id-shaped values (15/18-character
Salesforce ids) as well as `*Id` field names.

**Never deployable**, because the platform maintains them: `Dg_*`, `DataGraphStateTable*`, `Unified*`, `AAL_*`,
`*_SM_<n>`, `*_SMH_<n>`, `*_<epoch>_ID__dlm`, `*_VALUE__dlm`, `*_S<n>__dlm`. In one run these were 114 of 136
unreadable artifacts. Exclude them from plans.

## 9. Drift scope versus rebuild scope

| | `drift` (default) | `rebuild` |
|---|---|---|
| Reads from source | every definition | definitions of the absent only |
| Reads from target | every definition | names only |
| Finds artifacts that differ | yes | **no** |
| Safe when the target's state is unknown | yes | no |

`rebuild` is only for a target you have just wiped. On one org pair it skipped 33 artifacts present in both orgs, 30
of which were actually different. Measured cost: 302 s versus 90 s on a full org, 150 s versus 84 s on a wiped
target. A rebuild-scoped run must say in its output and in the selection file header that it compared no definitions.

## 10. Journals, resume, history

- Write the run journal and fsync after every step, with the platform's error text verbatim. Consoles clip messages
  at about 150 characters; two failures were investigated the hard way before anyone opened the journal.
- `rerun --run <stamp>` re-attempts only unfinished steps.
- Re-running a completed deployment must be a no-op (proven Aug 2026).
- Long runs (one to two hours for a full environment) must survive the terminal: use `tmux`/`screen`. A killed run is
  safe to re-issue; it re-reads the live target.

## 11. What the pipeline cannot do

Report these as manual prerequisites; never skip them silently.

- Credentialed connections (Snowflake, Databricks, CRM, file, commerce). Credentials read back masked. Only Ingestion
  API and web/mobile app (`StreamingApp`) connections are recreatable.
- Key qualifier designations (UI-only; see `field-fidelity-and-key-qualifiers.md`).
- Ingested Databricks (and other ingest-mode `DataConnector`) streams: a data kit or the UI.
- File uploads: the upload is manual; the stream over an uploaded file can be created over Connect REST
  (`UploadedFiles` connector, `datastreamType: CONNECTORSFRAMEWORK`) or kit-deployed.
- Standard `ssot__` object schemas: their custom fields and mappings are portable; the object is not.
- Machine learning models: no artifact kind.
- Data space filters with an operator the field type does not support: the platform answers 200 and silently keeps
  the old filter. Read the member back.

## 12. Data spaces

- A DLO deploy must carry the data space filter it has in the source; enrolling it unfiltered silently hands the
  target rows the source withheld.
- Filter write shape: `{"filter": {"conditions": [...]}}`; a flat array is refused `JSON_PARSER_ERROR: unexpected
  array`. `Equals` and `EqualsOperator` both work; `IsNull`, `IsNotNull`, `IsEmptyString`, `IsNotEmptyString` are
  accepted though missing from the input enum.
- A new transform's output DLO lands outside every data space; enrol it in `default` before mapping it or querying it
  with `query-sql` (Oct 2026).
- Member PUT body is nested: `{"members": {"members": [{"memberName": "X__dll"}]}}`.

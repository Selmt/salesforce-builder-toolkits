# Agent instructions — Data 360 org-to-org DevOps

Paste into a system prompt, `AGENTS.md` / `CLAUDE.md`, or a project rule when an agent moves Data 360 configuration
between orgs, repairs drift, tears a rehearsal org down, or creates an Einstein Studio no-code model.
Detail lives in `runbook/`; failures in `GOTCHAS.md`. Predictive models: `runbook/predictive-models.md`.
Do not send the user to the Einstein Studio UI because `POST /ssot/machine-learning/model-setups` is missing
from the published spec; that call succeeds (2026-11-25).
Endpoints, body shapes, categories and type vocabularies: `runbook/connect-api-catalog.md`; DMOs and mappings:
`runbook/dmo-mapping.md`. A working deploy engine that follows these rules is the D360 DevOps repo
(see README "Reference implementation"); its presets and org tags
belong to the project it was built on, so swap in the current project's before any run.

## Orgs and safety

1. **Name both orgs on every command.** `<SOURCE>` is read-only. `<TARGET>` is written to. Never rely on a CLI
   default org or an ambient environment variable. Before the first write, print the resolved instance URL of the
   target and state it: "Writing to `<TARGET>` (`https://<target-host>`)." Confirm on the hostname, not the alias.
2. **Dry run first, always.** Show the plan, then re-run the identical command with apply. Bind every apply to the
   target URL (`--confirm-target-url` or an equivalent check that refuses if the alias now resolves elsewhere).
3. **Keep a protected-org denylist in code**, checked against both the alias and the resolved host before anything
   is planned. Production and the source of truth are on it. A teardown never runs against a protected org, not
   even plan-only.
4. **Nothing is done because a call returned 200, 201 or 204.** Done means read back from the target and matching.
   A write that cannot be read back is "unconfirmed", which is a failure for exit-code purposes.
5. **A 404 is not absence** unless the same request shape returns a known-present object (a control read). Your
   client may already prefix `ssot/`; `ssot/ssot/...` 404s exactly like a missing object.
6. **Back up before any delete or recreate**: the full definition of the artifact and of everything bound to it.

## Route

7. **Hybrid route.** Data kits only for streams the Connect API refuses (ingest-mode Databricks and other
   `DataConnector` ingest streams). Uploaded-file streams go through Connect REST (`UploadedFiles` connector,
   `datastreamType: CONNECTORSFRAMEWORK`).
   Everything else through Connect REST. Kits run first. Data graphs, calculated insights and segments are never
   created through a kit; kit graph deploys were still failing at scale in October 2026.
   An **installed Salesforce-managed product kit** (not an org-built kit) may also be deployed for its standard CRM
   bundles (`runbook/connect-api-catalog.md` §12). Kit retrieves (`DataKitObjectTemplate`, `DataSource`) can embed
   connection secrets; keep them out of shared repos.
8. **Kit procedure:** retrieve the manifest from `GET /ssot/datakit/{kit}/manifest` (singular `datakit`), `sf project
   retrieve`, delete every `KQ_*` file under `force-app/main/default/objects` after **every** retrieve, `sf project
   deploy -o <TARGET>`, then instantiate with `POST /ssot/datakit/{kit}?asyncMode=true` (singular) and poll
   `GET /ssot/datakit-deployment-job/{jobId}`. For ingest Databricks and uploaded-file bundles `connectorType` is
   `MORECONNECTORS` with `bundleConfig.connectionName`, not `EXTERNAL`. Read each expected stream back by name.
9. **Order by dependency, not by list:** connections → streams → landing objects → transforms → DMOs → mappings
   (in the source's creation order: the first mapping fixes a DMO's category) → relationships → key qualifiers →
   identity resolution → calculated insights → data graphs → segments → activations. CIs come **before** data
   graphs. A transform's output DLO must exist before the transform; a mapping onto a transform output comes after
   the transform is ACTIVE. Where the scope includes them: search indexes after data graphs, activation targets
   before segments, data action targets before data actions. Derive edges per artifact
   (`runbook/connect-api-catalog.md` §5) rather than trusting this list.
10. **Wait for what you just created to exist** before the next dependent write (bounded, about 180 s). Wait for
    "reads back", not for ACTIVE: file-upload streams rest at INACTIVE until a CSV is uploaded. A data graph POST
    can fail silently in some orgs, so read every graph back too.

## Writing

**Categories flow from the DLO to the DMO, never back** (2026-10-29). The stream's category is chosen by what the
data is. A DMO reads `UNASSIGNED` until its first mapping and then inherits the category of that DLO; it has no
category of its own to read. A DMO that already shows a category has a mapping: list it with
`GET /ssot/data-model-object-mappings?dmoDeveloperName=<dmo>` before you conclude anything, and never pick a
stream's category because of what a DMO shows.

11. **Read shape is not write shape.** Strip read-only fields the parser names, one at a time. Restore enum casing
    (`bridge`→`BRIDGE`, `day`→`Day`, `NOT_SCHEDULED`→`NotScheduled`). HTML-unescape SQL, criteria and formulas
    before posting back. Never send a source org's record ids (`segmentOnId`, `marketSegmentId`, user ids).
    Categories are fixed at creation: read them from the source, never guess. UPSERT streams need
    `recordModifiedFieldName`; Engagement objects need an immutable `eventDateTimeFieldName`. CI SQL reads DMOs and
    CIs, never DLOs. Bodies copied from MCP tool notes are not REST bodies (README, conflict 10); check them against
    the spec example.12. **Names the platform mints are followed, not reconstructed.** Ingestion API stream names, landing object names
    (40-character truncation, `PR_` objects) and data graph field `devName`s differ per org. Match streams on
    (connector type, connection, source object) or on base name plus same connection plus ≥95% field overlap; refuse
    anything weaker rather than creating a duplicate.
13. **Listings lie.** Page with an explicit offset until the declared total, de-duplicate, follow `nextPageUrl` only
    while it advances, never ask for `limit` above 200 (it errors), and treat a short or failed read as
    "unreadable", never as "empty". Confirm a missing name with a direct GET.
14. **Key qualifier designation is UI-only.** No API sets one (still true in October 2026; file-based data kits
    gained key qualifier syntax in September 2026, untested here). List what the target lacks, stop before the tier
    that reads `KQ_` columns, and ask a person to make the designations in Data Cloud Setup.
15. **Changing an existing artifact:** segment criteria by PATCH (keeps `marketSegmentId`); transform by PUT (full
    replace); DMO mapping pairs by PATCH on `.../field-mappings/{fieldMap}` (merge). Data graphs and CI SQL changes
    are delete + create and are destructive; run them only behind an explicit flag and after backing up and clearing
    consumers. Do not use an in-place data graph edit endpoint until it is documented and tested on a rehearsal org. CI SQL that
    needs a subquery, CTE or `COUNT(DISTINCT ...)` uses `"queryDialect": "DCSQL"` with a publish schedule.
16. **Scoped deploys write only what was named.** If a named artifact needs a dependency the target lacks and that
    dependency is out of scope, stop and say so rather than creating it.

## Teardown

17. **Connect API only.** No destructive Metadata deploys, no `sf data delete record` on `DataStream`, no Tooling
    PATCH on flows. Name such residue for a person instead.
18. **Delete consumers before what they consume:** activations → segments → data graphs → CIs → identity resolution
    → segment-membership DMOs → relationships → mappings that are not the last on their DMO → DMOs → transforms →
    transform-output DLOs → data streams (`?shouldDeleteDataLakeObject=true`) → orphaned landing objects → kits →
    connections (by id).
19. **DMO first** when a landing object is the last thing mapped to a DMO: delete the DMO (it takes the mapping),
    then the landing object, then the stream. A standard `ssot__` DMO accepts this too, but only delete one whose
    last mapping is yours and that no other consumer uses.
20. **A refusal describes the instant, not the artifact.** Deletes settle after the pass that asked. Settle only
    after a pass that accepted something, re-plan, ask once more, and report only refusals that survive the settle.

## Diagnosing

21. Read the full error from your run journal before reproducing anything; consoles clip at about 150 characters.
22. For an opaque Connect API ErrorId, give the number in parentheses (the stack trace id) to support, who can look it up in the platform logs.
23. Run every new check against the source org too. If the source also "fails", the check is broken.

## Do not

- Retry a 400 from `POST ssot/data-streams` without reading back first; it can create the stream anyway.
- Treat `deployment-status` on a kit component as the verdict, or `componentIds: []` as failure.
- Use `--repair-unhealthy`-style delete-and-recreate on a segment that is merely `PROCESSING`.
- Re-issue a delete against a stream already in `DELETING`; poll SOQL instead.
- Rebuild a stream from its own GET without `?includeMappings=true`; you will lose its formula columns silently.

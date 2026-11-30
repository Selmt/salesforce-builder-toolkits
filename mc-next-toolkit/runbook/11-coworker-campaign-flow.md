# 11. End-to-end campaign flow in Coworker (review → segment → brief → copy)

One Coworker chat that reviews the last campaign, builds the next audience, saves the brief and writes the email
copy, by handing each step to the specialist agent. Built and tested headlessly in a retail production org
on 2026-11-09. Skill mechanics (create, scope, publish, test) are in `../../coworker-toolkit/SKILLS.md`.

## Status (2026-11-09)

| Step | Agent | Works through Coworker? |
|---|---|---|
| Campaign review (two periods, % change) | Data 360 Data Q&A | **Yes** |
| Breakdown by tier / standard KPI | Semantic-model analyst agent (Agent Script on `AnalyzeSemanticData`) | **Yes** |
| Data question routing (analyst vs Data Q&A) | skill *Answer Data Questions* | **Yes**, both directions |
| Country breakdown | Data Q&A | **Yes**, after an enrichment naming the country field |
| Propose a segment | Data 360 Marketing Agent | **Only with attribute names in the hand-off** (see below) |
| Create the segment | Data 360 Marketing Agent | **No, not yet**: path resolution times out on mixed-cardinality paths, and after the workaround the agent claims "created" without creating (product defect, fix expected 15–24 Nov 2026; see below) |
| Brief and campaign | Campaign Creation Agent | Tested 2026-11-05 by naming the agent |
| Subject lines and preheaders | Content Builder Agent | Tested 2026-11-05 by naming the agent |

## Agents to have in the org

| Agent | Purpose | Note |
|---|---|---|
| Coworker (`SearchAgent`) | Orchestrates and runs the skills | Skills must be scoped to it |
| Data 360 Data Q&A (`DataQnAAgent`) | Ad-hoc SQL questions over every DMO | Reads the semantic enrichments |
| Semantic-model analyst (custom Agent Script) | Governed measures and breakdowns | Pin the model id; list measures and dimensions in the instructions (`tableau-next-toolkit`) |
| Data 360 Marketing Agent | Segments: propose, create, count, publish | Keep the Agent Script version; delete old-builder duplicates |
| Campaign Creation Agent | Brief, campaign record | |
| Content Builder Agent | Email copy and content | |

## Build order for a new org

1. **Data first.** Streams, mappings, the segment-on object (Individual for person sends, `runbook/01`), and the
   loyalty / transaction DMOs with their join path to it. Note which fields are empty.
2. **Semantic enrichments** (`../../data360-semantic-enrichments-toolkit/`): business rules for Data Q&A
   (measures, date field, value lists, empty fields), **plus**:
   - one always-include statement on the segment-on object: "segments are built on <object>; reach <loyalty
     data> through <join path>; don't use <other person objects>",
   - one on the segment-on object and one on the transaction object with the segment attributes: "<tier> =
     <Object> Name; a purchase = <Subtype> Name '<value>'; dates on <date field>; don't use <empty fields>",
   - one for country (or other attributes users name) on the object that holds it and on the member object.
   After every load run `enable --tag <tag>`: the conflict check can switch **older** statements off when an
   overlapping one is saved (2026-11-09: four statements, including the tier rule, were disabled).
3. **Analyst agent** on the semantic model, if the org has one.
4. **Skills, created inside Coworker** (Skills → New → paste → Confirm), so they are scoped to Coworker. Templates:
   `../templates/coworker-skills/`. Shared rules go at the end of every skill.
5. **Test headlessly** with `../../coworker-toolkit/templates/scripts/coworker_chat.py`, one prompt per skill,
   and compare every number with your own SQL.

## Skills (templates in `../templates/coworker-skills/`)

| Skill | What it does |
|---|---|
| Answer Data Questions | Routes a data question: standard model measures and breakdowns → analyst; period comparisons, fields outside the model, consent, segments, "show the SQL" → Data Q&A. One agent per question, never merge numbers |
| Campaign Review | Period vs previous period of equal length (Data Q&A), buyers by tier (analyst), three-bullet summary |
| Build Segment | Propose on the segment-on object → user confirms once → create (separate hand-off, "do not count") → count (separate hand-off) → publish only on request |
| Campaign Brief and Copy | Brief and campaign (Campaign Creation Agent), subject lines and preheaders per language (Content Builder Agent) |
| Plan the Next Campaign | Runs the three above in order, waits for "continue" between steps |

## Choosing between the analyst agent and Data Q&A

Same question in both (2026-11-09): the analyst's tier breakdown added up exactly to Data Q&A's buyer total, and
its definitions never vary. But asked for two periods it returned a day list including a day outside the period,
and its model had no country. Data Q&A gave period totals with % change, any DMO, and the SQL. Use both, routed by
a skill; don't pick one.

## Segments through the Marketing Agent: what actually happens

- With only the user's words ("Employee-tier members with no staff-shop purchase since <date>") the Marketing
  Agent asks which attribute means the tier, the purchase and the date, or picks wrong ones: an empty
  Establishment Name, a subtier, Brand, Unified Individual. Enrichments on the segment-on object and the transaction
  object gave the right proposal in 1 of 3 skill runs; two runs told "choose from the semantic enrichments, don't ask" still chose the empty field.
- With object and attribute names in the hand-off ("Include: Loyalty Member Tier Name equals Employee. Exclude:
  Loyalty Transaction Journal where Loyalty Journal Subtype Name equals <value> and Activity Date on or after
  <date>") the proposal was exactly right every time.
- **So:** a Build Segment skill needs a short attribute table for the attributes users name (tier, purchase,
  date, country). That is the one place the definitions have to live outside the enrichments.
- Creating the segment through Coworker failed on 2026-11-09: in a new hand-off the Marketing Agent re-asks the
  attribute mapping, and the confirmed create then timed out (90 s). Until that is fixed, demo the creation in the
  Marketing Agent directly, or open the Marketing Agent from Coworker's answer.
- **Why creation fails (platform logs, core pod index, `"<org id>" "SB_PERF"`, 2026-11-09).** The Marketing Agent's
  builder logs one `SB_PERF` line per action: `extractConditions`, `selectSegmentOnEntity`, `selectMappingDmos`,
  `searchAlmAttributes`, `mapConditions`, `resolveValues`, `resolvePaths`, then the create. Two failures:
  1. `resolvePaths` ends after ~306 s with `gateway_timeout` (`SocketTimeoutException` in
     `getAllPathsBetweenDmos`, `almMixedCardinality: true`) on a path that goes 1:N then N:1, here journal subtype
     → journal → member → Individual. Identity resolution relationships multiply the paths (Segmentation
     engineering, Salesforce support, 2026-10-30). **Workaround:** filter on the 1:N object itself (the
     journal's own subtype id field) instead of the N:1 lookup object; then the timeout is gone.
  2. After `resolveValues`, a "confirm" goes to the agent's router instead of the builder: no `resolvePaths` and
     no create are logged, yet the agent answers "Segment created" (5 times in one test, no segment in the org).
     Same defect reported 2026-11-05 in a support case ("claims success but not produce a segment").
  Add "Make sure to confirm after each step." to the hand-off so each turn stays under the time limit, and
  always verify creation in the org (`SELECT Id, Name FROM MarketSegment WHERE CreatedDate = TODAY`), never from
  the agent's reply.
- Check every segment's JSON (`GET /ssot/segments/<apiName>`): `segmentOnApiName`, the subtype vs type field and the
  date field. A segment built on a type instead of a subtype and an empty date field showed a plausible count.

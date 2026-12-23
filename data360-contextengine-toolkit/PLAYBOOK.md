# Data 360 Context Engine: retrieval playbook

How to take **documents** or **structured rows** (approved claims, short regulated texts) to a
grounded Prompt Builder / Agentforce answer in Data 360, and how to make retrieval good enough
for regulated content. Everything marked **Verified** was built and measured in customer work
(pharma medical information, ~23k German PDFs, Oct 2026; structured product-claims index, Nov
2026).

## 1. Architecture

```mermaid
flowchart LR
  S3[(S3 folder<br/>PDFs)] -->|ObjectCreated / Removed| L[Notifier Lambda]
  L -->|unstructuredIngest| UDLO[UDLO<br/>Directory_Table] --> UDMO[UDMO<br/>one row per file]
  CSV[(metadata CSV<br/>same S3 connection)] --> DS[S3 data stream] --> MDLO[metadata DLO] --> MDMO[metadata DMO]
  UDMO -- "1:1 on FilePath<br/>source = UDMO" --> MDMO
  UDMO --> SI1[Search index<br/>Docling, text PDFs]
  UDMO2[UDMO scanned] --> SI2[Search index<br/>LLM parser, no text layer]
  MDMO -. prepend + prefilters .-> SI1
  MDMO -. prepend + prefilters .-> SI2
  SI1 --> R1[NoCode retriever] --> E[Ensemble retriever]
  SI2 --> R2[NoCode retriever] --> E
  E --> PT[Prompt template<br/>EinsteinSearch:...results]
```

| Layer | Object | Notes |
|---|---|---|
| Source | S3 bucket + file notifications | UDLO is fed by notifications, not by a scan (see §3) |
| Files | UDLO → UDMO (`Directory_Table`) | Fields: `FilePath__c` (PK), `ResolvedFilePath__c`, `ContentType__c`, `Size__c`, `Col1`–`Col5` (never filled by S3), `Metadata__c` |
| Metadata | CSV → data stream → DLO → DMO | The only supported way to bring per-file metadata into the RAG pipeline |
| Index | Search index (hybrid) | Creates `<name>_chunk__dlm` and `<name>_index__dlm` |
| Retrieval | NoCode retriever per index, Ensemble across indexes | Referenced in the template as `{!$EinsteinSearch:<Retriever_Api_Name>.results}` |

## 2. Before you build: inspect the corpus

Do this first. In the POC, two corpus problems explained almost all of the bad answers.

1. **Duplicates.** CMS/DAM exports repeat the same document under new timestamps, `_1/_2/_3`
   suffixes and several naming schemes. Measure from S3 (ETag + size), not from the DMO.
   **Verified:** ~23k files → ~2k unique documents (91% of chunks were exact duplicates).
   Top-k results were five copies of one passage, so the LLM effectively got one source.
2. **Text layer.** `pdftotext file.pdf - | wc -c` on every file. Zero characters means scan or
   print artwork with outlined text. Docling produces no chunks for these.
   **Verified:** ~50 of ~2k PDFs (about 2.5%) had no text layer; most had no embedded images either (vector
   outlines), so Docling's image processing would not help.
3. **What the file name really says.** Asset IDs were reused across exports, so a `bvstudy`
   file contained an SmPC and an old export held a different document. Page-1 text must win
   over the file name when deriving metadata.
4. **Junk.** Table-header-only pages, chart axis numbers, print marks. They become tiny chunks
   that score highly on keyword matches.

Tools: `scripts/s3_dedup_plan.py` (plan by name and content), `scripts/s3_dedup_apply.py`
(archive outside the notifier prefix → verify → throttled delete).

## 3. Ingestion (S3 → UDLO)

- Create the UDLO in the UI (Data Lake Objects → New → From External Files → Amazon S3 →
  unstructured, directory + `*.*`). **Verified:** `POST /ssot/data-lake-objects` with a
  `dataSource.directoryAndFilesDetails` block returns 500; there is no Metadata API type for it.
  Internal teams use other paths, but none is supported for customers.
- One UDLO maps to one UDMO and cannot be shared across dataspaces. Overwriting the same S3 key
  upserts; a delete followed by an add is not order-guaranteed.
- The UDLO is populated by S3 notifications through the customer notifier Lambda. **Verified:**
  files already in the folder when the UDLO is created are not picked up. Re-fire events by
  copying each object onto itself (`copy_object` with `MetadataDirective=REPLACE`).
- Deletes propagate the same way: each `ObjectRemoved` becomes a Data 360 delete. **Verified:**
  ~20k deletes in batches of 500 every 45 s, all accepted, no Lambda errors.
- The bucket may have no versioning. Copy anything you delete to an archive prefix **outside**
  the notification prefix first, or the copies are ingested.
- Content harmonization can be ticked when creating the UDLO. It adds `_harmonized` and
  `Engagement` objects for the Content Viewer and does not affect retrieval (see §9).

### 3a. A few files and no S3: Agentforce Data Library from the CLI (AI POC, Oct 2026)

For a handful of documents (SOPs, guidelines, decks) that have to ground a prompt, do not build a
custom object or CSV pipeline. One CLI flow provisions the whole stack (UDLO, UDMO, hybrid search
index with Docling + LLM image pre-processing, chunk and vector DMOs, NoCode retriever):

```bash
sf agent adl create -o <org> -n "<Label>" --developer-name <Api_Name>_Lib \
  --source-type sfdrive --index-mode enhanced --description "<what and why>"
sf agent adl upload -o <org> -i <1JD library id> -f "<file1.pdf>" -f "<file2.pdf>"
sf agent adl status -o <org> -i <1JD library id>        # stages: DLO, DMO, SEARCH_INDEX, RETRIEVER, INDEXING
sf agent adl get -o <org> -i <1JD library id>           # per-file status + retriever id
sf agent adl file add|delete ...                        # change files after provisioning
```

**Verified:** two sample PDFs, all stages SUCCESS in about 2 minutes; index `ADL_<name>` is
`HYBRID`, `REALTIME`, section-aware 512-token chunks with headings kept. Read the retriever API
name with `d360_retriever_get` (`File_<Api_Name>_Lib_1Cx_<hash>`) and ground the template with a
`templateDataProviders` entry (`invocable://getEinsteinRetrieverResults/<name>`, parameter
`searchText`) plus `{!$EinsteinSearch:<name>.results}` (§7). Probe with
`hybrid_search(TABLE(ADL_<name>_index__dlm), '<question>', '', 5)` and read `Chunk__c` from the
function output (real-time index, §6). There is no deployable metadata type for a data library.

Intelligent Context is the UI path for the same goal; in one org (Oct 2026) its create and
`/status` / `/chunks` endpoints existed but the presigned-upload endpoint was not in the public
spec and returned `NOT_FOUND` on v66–v68, so use the data library CLI unless the hosted Data 360
MCP (ContentLens tools) is connected to the org.

## 4. Metadata DMO (the main quality lever)

S3 does not populate `Col1`–`Col5`. Build a CSV keyed by the exact `FilePath__c` value
(`<folder>/<file name>`), load it with an S3 data stream on the same connection, map DLO → DMO,
and relate it 1:1 to the UDMO.

| Column | Use |
|---|---|
| `FilePath` | Primary key; must equal `FilePath__c` on the UDMO |
| `ProductName`, `Brand`, `Strength`, `ActiveSubstance` | Prefilters, citations |
| `DocumentType` (+ local-language label) | Prefilter (`DocumentType__c = 'SmPC'`) |
| `Language`, `ExportDate`, `RevisionDate`, `AssetId` | Filters, versioning |
| `ChunkContext` | One short string prepended to every chunk, e.g. `Sertralin <Brand> 100 mg Filmtabletten - Bioverfügbarkeitsstudie` |

Rules that held up in the POC:

- Keep `ChunkContext` short (≤ 90 characters). Prepend is skipped when it does not fit the
  chunk token budget.
- Leave a value empty rather than guess. The worked extractor
  (`examples/pharma-document-rag/build_document_metadata.py`) reached 94% product names and left active
  substance empty for 60% instead of filling it with headings.
- Put the CSV in a folder the UDLO does not read, but under the connection's parent directory.
- **Relationship direction matters.** Create it with the **UDMO as source**:
  `UDMO.FilePath__c → MetadataDMO.FilePath__c`, `OneToOne`, `relationshipOwner: DataCloud`.
  **Verified:** with only `Metadata → UDMO`, search index creation with related prepend fails
  with HTTP 500. Write field is `relationshipOwner`; the spec example's `owner`/`creationType`
  are rejected.
- Use the stream in UPSERT mode only if keys never change; moved files leave stale rows.
- **Prepend values are written at chunking time.** Decorator fields do not pick up incremental
  updates to the metadata DMO, so a corrected CSV only reaches existing chunks after the
  affected files are re-ingested (re-fire their S3 events) or the index is rebuilt.

## 5. Search index

Build every index next to the live one and switch the retriever when it is READY. Existing
indexes cannot be edited, and a Day-0 rebuild without hot swap drops the live vectors first.

| Setting | Text PDFs | PDFs without text layer |
|---|---|---|
| Parser | `docling_parsing` | `parse_documents_using_llm` (Claude Sonnet 4.6 / GPT-5.4 / Gemini 3.5 Flash) |
| LLM prompt | – | **Replace the default.** The default rewrites content into "complete sentences" and expands abbreviations. Use `templates/llm_parser_verbatim_prompt.txt` |
| Chunking | `section_aware_chunking`, 512 / 50 | same |
| Prepend | `ChunkContext` from metadata DMO | same. **Verified working** with the LLM parser (~97% of chunks); needs UDS release 9A or later, earlier orgs drop it silently |
| Embedding | `multilingual-e5-large` (512-token cap) | same |
| Search type | `HYBRID` | same |
| Citations | `page_number` | same |
| Prefilter fields | `DocumentType`, `Brand`, `Language`, `ProductName` via the 1:1 relationship | same |
| Ranking | Avoid recency on export dates after dedup | – |

Create with REST, not the Data 360 MCP: **Verified** the MCP `d360_search_index_create` tool
drops chunking decorators silently (index created without prepend). Read the index back and
check `chunkingConfiguration.perFileExtension[0].decorators` before trusting it.

Results in the POC (same questions, old vs new index):

| | Before | After |
|---|---|---|
| Chunks | ~420k | ~42k |
| Distinct chunk text | 9% | 93% |
| Build time | hours, ended FAILED | 17 min, READY |
| "Cmax of Sertralin" (EN question) | wrong SmPC | the bioavailability study table |
| "Moxifloxacin contraindications" | Naproxen table headers | Moxifloxacin SmPC + leaflet |

### 5a. Custom Code Chunking — Data 360 Code Extension Function (Nov 2026, v68.0)

`section_aware_chunking` packs sibling headings/paragraphs together up to `max_tokens`. On FAQ
documents (where each Q&A is ~50–130 tokens), the default 512-token setting packs 4–6 unrelated
Q&As into a single chunk. Lowering `max_tokens` (e.g. `150`, overlap `25`) helps, but still causes
overlap bleed or mid-answer splits on longer Q&As.

When you need deterministic, domain-aware chunking inside Data 360 (without maintaining an external
pre-chunking pipeline), deploy a **Data 360 Code Extension Function** (`SearchIndexChunking`) and
reference it from the search index:

1. **Enable Code Extension** in Data Cloud Setup (one-time org toggle).
2. **Scaffold and deploy** using Python 3.11 + `salesforce-data-customcode` SDK:
   - `datacustomcode init --feature SearchIndexChunking` (or start from `templates/custom_code_chunker/entrypoint.py`, which needs zero third-party PyPI dependencies).
   - Deploy with `datacustomcode deploy` (e.g. `CPU_L`) and confirm status is `Active` / `Deployed`.
3. **Wire into a parallel Search Index** via `POST /ssot/search-index` using
   `templates/search_index_custom_code_chunker.json`:
   ```json
   "config": {
     "id": "custom_code",
     "userValues": [{ "id": "function_name", "value": "<code_extension_function_name>" }]
   }
   ```
   `docling_parsing` still runs upstream, so the function receives structured Docling elements
   (including heading metadata, `page_number`, `source_dmo_fields`, and `prepend` decorators) and
   returns `SearchIndexChunkingV1Response`.

**Verified (Nov 2026, v68.0, 29-Q&A FAQ DOCX):**

| Strategy | Chunks produced | Behavior |
|---|---|---|
| `section_aware_chunking` (512 / 0) | 6 | Packed 4–6 Q&As per chunk |
| `section_aware_chunking` (150 / 25) | 28 | Better granularity, but overlap bleed and 1 split Q&A |
| `custom_code` (`templates/custom_code_chunker/entrypoint.py`) | **29 / 29** | Exact 1 Q&A per chunk, zero overlap bleed, ~80–88% smaller retrieval payload, #1 hit on all test queries |

**v1.1 (Nov 2026, local tests):** unescapes HTML entities, uses heading metadata and drops the `?` rule when headings exist, keeps multi-paragraph answers with their question, prepends H1 category headings, keeps intro text of 120+ characters. Deployment, production move and rollback: `runbook/custom-code-chunker.md`.

This pattern also applies when a customer currently maintains an external pre-chunking pipeline
(e.g. Databricks / Python scripts) to preserve domain chunk boundaries: custom code chunking lets
Data 360 keep the original files (so Enterprise Knowledge Content Viewer, page citations, and
Docling/LLM parsing still work) while applying custom boundary rules natively at index time.

## 6. Retrievers

- NoCode retriever per index (`templates/retriever_nocode.json`). Every output field needs a
  relationship path back to the index's source UDMO; for chunk fields that is
  `chunk.SourceRecordId__c → UDMO.FilePath__c`. Without it: 400 `has no output field
  relationships`. Metadata fields go through `MetadataDMO.FilePath__c → UDMO.FilePath__c`.
- Ensemble retriever across indexes (`templates/retriever_ensemble.json`): `queryType:
  Ensemble`, `referencedRetrievers: [{id}, {id}]`. **Verified** answers drawing on both the Docling
  index and the LLM-parser index in one generation. Limits: NoCode children only, no dynamic
  prefilter, results merged with Reciprocal Rank Fusion; parent and children block each other
  on deactivate/delete (remove the ensemble first).
- Intelligent Context retrievers (`ownerType: IntelligentContext`, CustomSql) only cover the
  files uploaded into that IC configuration until it is published. **Verified:** a template
  grounded on one answered from 5 laptop-uploaded files, not the full corpus in S3. `COUNT(*)` on the IC
  index DMO returns 0 by design (stored in Milvus) while `hybrid_search()` returns rows.
- Prefilter syntax in `hybrid_search(TABLE(idx), 'q', 'DocumentType__c = ''SmPC''', k)` uses the
  plain field name; qualified names fail. For 1:N related fields the value is a text array: use
  `array_contains_any(...)`.
- Real-time (ADL file) indexes created after 2026-07-09: do not join `hybrid_search` to the chunk
  DMO (returns 0 rows); read `Chunk__c` / `SourceRecordId__c` from the function output.

### 6a. Custom SQL retrievers (joins, post-filters, regulated / structured rows)

Use Custom SQL when NoCode is not enough: join the source DMO for fields that are not on the
chunk, apply a `WHERE` the NoCode prefilter cannot express reliably, or return only stored
wording columns for verbatim grounding.

**When to use which**

| Need | Prefer |
|---|---|
| Chunk + a few related metadata fields, static prefilter | NoCode |
| Merge several NoCode indexes | Ensemble (NoCode children only) |
| Parent-page URL with image caption, array prefilters, `WHERE` on source columns, return claim ID / wording / reference as columns | Custom SQL |

**Create over Connect API (GA).** `POST /services/data/v67.0/ssot/machine-learning/retrievers`
with `configuration.queryType: CustomSql`. Payload shape follows the Builder UI (GA 264.7). Template for regulated claim-style rows:
`templates/retriever_customsql_structured_claims.json`. For web image + parent page joins use
`templates/retriever_customsql_web_images.json` (SQL pattern; create with the same
`configuration.queryType: CustomSql` wrapper).

```bash
# fill placeholders, then:
python3 scripts/d360_client.py <org> POST machine-learning/retrievers \
  @templates/retriever_customsql_structured_claims.json
# or: sf api request rest "/services/data/v67.0/ssot/machine-learning/retrievers" \
#       -o <alias> --method POST --body @filled.json
```

**Review before create.** `POST …/machine-learning/retrievers/actions/review` takes the
*configuration body only* (no top-level `label` / `dataSpaces`) — otherwise
`JSON_PARSER_ERROR: Unrecognized field "label"`. Review validates SQL and returns select
columns / suggestions; create persists and syncs to AIMS.

**SQL pattern for a structured source DMO** (one short text field per row, e.g. approved claims):

1. `hybrid_search(TABLE("<Index>_index__dlm"), :"SearchText", '', :"TopK")`
2. Join chunk DMO on `RecordId__c`
3. Join source DMO on `SourceRecordId__c` = source PK **and**
   `KQ_<PK>__c IS NOT DISTINCT FROM chunk.KQ_SourceRecordId__c`
4. `WHERE` source flags (e.g. `IsReplaced__c = false`)
5. `SELECT` the stored wording columns + `hybrid_score__c AS Score`;
   `ORDER BY` score `DESC` `LIMIT :"TopK"`

Named parameters use `:"ParamName"` (bound, not concatenated). Set
`mainUserQueryParameterName` and `searchOverallScoreColumnName` to match.

**Verified (manufacturer sandbox, 2026-11-19):** Custom SQL retriever created
programmatically over a Product Claim index; `IsReplaced = false` in SQL; WindBlock query
returned the current claim ID as top hit. Prefer returning `ClaimId` / `ClaimWording` /
`ClaimReference` as columns so the prompt can quote them, not free-form chunk paraphrase.

**Probing a Custom SQL retriever from scripts (sandbox, 2026-11-25, v68.0).** There is no
`POST /ssot/retrievers/{name}/actions/search` Connect endpoint. To smoke-test ranking and filters, read
`configuration.retrieverQueryTemplateDefinition.retrieverQueryTemplate` from the retriever, bind the `:"Param"`
placeholders yourself, and run the SQL with `POST /services/data/v68.0/ssot/query-sql`.

**Large structured hybrid index (sandbox, 2026-11-25, v68.0).** Confirmed end to end: a `HYBRID` +
`NEAR_REALTIME` index (`multilingual-e5-large`) on a transform-built structured profile DMO (>100k rows, 8
pre-filter fields), paired with a Custom SQL retriever whose optional filters use an `'ALL'` wildcard, for example
`(:"Country" = 'ALL' OR Source.Country__c = :"Country")`.

**Belt and suspenders for superseded rows.** If a NoCode prefilter on `IsReplaced` still surfaces
replaced wording in practice, drop replaced rows from the ingested CSV **and** keep the SQL
`WHERE`. Do not rely on Search Manager / Enterprise Knowledge’s own index for this filter —
that path cannot use your custom index (§11).

**Wire to a Knowledge Agent / Prompt Builder, not Agentforce Answers.** Ground the template with
`{!$EinsteinSearch:<Retriever_Api_Name>.results}` and instruct “quote ClaimWording exactly with
ClaimId and ClaimReference”. Attach that template to a Knowledge Agent action. Enterprise
Knowledge Agentforce Answers runs on the Search Agent with no configurable prompt; Skills do not
apply on that path (Coworker / employee-agent skills only). Prefer **Retriever Actions (§6b)** when
the org has them and you do not need a prompt template for formatting / verbatim rules.

### 6b. Retriever Actions (Beta) — agent action without a prompt template (2026-11)

Attach a Data 360 retriever (NoCode, Custom SQL, or an express-library / ADL retriever) **directly
as an Agentforce action** on a subagent. No Prompt Builder template, no
`getEinsteinRetrieverResults` data provider, no Agentforce Data Library required for the wiring
step (you still need the retriever itself).

| Check | How |
|---|---|
| Is the type on the org? | Tooling describe `GenAiFunctionDefinition.InvocationTargetType` includes picklist value `retriever` / label `Retriever` (verified, API 68.0, 2026-11-19) |
| Already created? | `SELECT DeveloperName, MasterLabel FROM GenAiFunctionDefinition WHERE InvocationTargetType = 'retriever'` (Tooling) |
| Create in UI | Setup → Agentforce Asset → New Agent Action → Reference Action Type **Retriever** → pick the Data 360 retriever → add the action to a subagent ([help](https://help.salesforce.com/s/articleView?id=ai.agent_actions_custom.htm&type=5)) |

**When to prefer it**

| Goal | Prefer |
|---|---|
| Call Custom SQL / NoCode from an agent, skip prompt-template LLM hop, pass action inputs | **Retriever Action** (this section) |
| Verbatim regulated wording with a hard prompt instruction | Prompt template (§7) still, or Retriever Action **plus** topic/script instructions that quote columns |
| One ADL answering many topics via `AnswerQuestionsWithKnowledge` | ADL + AQWK; pass **dynamic pre-filter** params from topic instructions or Apex (do not expect `User.*` to auto-bind into Custom SQL `:"Param"`) |
| Classic Prompt Builder grounding | `{!$EinsteinSearch:…}` + `getEinsteinRetrieverResults` (§7) |

**Parameters / variables.** Custom SQL named params (`:"SalesOrg"`, `:"SearchText"`) bind cleanly in
Retriever Playground and Prompt Builder inputs. With ADL + AQWK, only a few values are injected
automatically (e.g. `locale`); runtime values for dynamic pre-filters must be **passed by the
agent** when it calls AQWK.
Retriever Actions put filter/query inputs on the **action** itself — best fit when you need the
agent to supply sales-org / persona / similar scoped values without a template.

**Agent Script wiring (verified 2026-11-19).** Declare the action with
`target: "retriever://<Retriever_Api_Name>"` (the Data 360 retriever `name`, e.g.
`Global_Sales_by_Account_1Cx_…`). Inputs that map to Custom SQL `:"Param"` names are:

| Action input | Binds to |
|---|---|
| `searchText` (required string) | `mainUserQueryParameterName` (often `:"AccountNumber"` / `:"SearchText"`) |
| `placeholder_<Param>` (string) | Custom SQL `:"<Param>"` — e.g. `placeholder_SalesOrg` → `:"SalesOrg"` |
| Numeric placeholders (e.g. `TopK`) | Still pass as **string** in Agent Script (`placeholder_TopK = "24"`). A JSON number → `INVALID_ARGUMENT_TYPE` expected String |

**Testing.** `sf agent preview … --use-live-actions` runs the real retriever. `--simulate-actions`
invents plausible numbers and never calls Data 360 — do not treat simulate output as proof.
Action success with empty `searchResults` means wiring is fine and the SQL matched **no rows**
(wrong key / wrong org code / no data), not a broken action.

**Structured / zero-copy source (no search index).** Custom SQL may query a mapped DMO
(`…__dlm`) directly — `SELECT … WHERE … GROUP BY …` — without `hybrid_search`. You need the
stream → DLO → **standalone DMO field map**; you do **not** need DMO relationships to Account /
IR for the retriever to work (filter keys are passed as action inputs). Prefer the **code**
column when CRM stores a short org id and Snowflake also has a long label field (e.g. filter
`SalesOrganizationCode__c = :\"SalesOrg\"`, not the label `SalesOrg__c`). Template:
`templates/retriever_customsql_structured_filter.json`.

**Verified (own create + live agent, 2026-11-19):** announced beta ([release note](https://help.salesforce.com/s/articleView?id=release-notes.rn_einstein_retriever_actions.htm&release=264&type=5)); field reports describe Custom SQL as an agent action.
Own: `POST …/machine-learning/retrievers` Custom SQL on a zero-copy Snowflake DMO; Agent Script
`retriever://…` action with `searchText` + `placeholder_*`; live preview returned non-empty
`searchResults` (Winter ’27 / API 68 sandboxes). Treat it as early access.

## 7. Prompt template

Use when you still need Prompt Builder (verbatim rules, multi-retriever formatting, generations
API tests). Skip this section if a Retriever Action (§6b) is enough.

- Ground with `{!$EinsteinSearch:<Retriever_Api_Name>.results}` and a matching
  `templateDataProviders` entry (`invocable://getEinsteinRetrieverResults/<Retriever_Api_Name>`).
- **Published versions are immutable.** Deploying an edited published version reports
  `Changed` and changes nothing. Add a new version and set `activeVersionIdentifier`
  (`scripts/prompt_template_add_version.py`, package.xml version ≥ 66.0), then retrieve again
  to confirm. Deploy the full retrieved file: versions missing from the deploy are deleted.
- Test headlessly: `POST /services/data/v67.0/einstein/prompt-templates/<Name>/generations`
  with `inputParams.valueMap["Input:<Input_Api_Name>"]`.
- Observed: with English instructions, Claude Sonnet answered German questions in English and
  turned decimal commas into points. State the answer language and "keep decimal separators
  exactly as in the source" as the last instruction.

## 8. Testing

- `scripts/retrieval_probe.py <org> --index <Index> [--prefilter ...] "question"` shows file,
  page and snippet per hit. Run the same question set against old and new index.
- Watch for: one file repeated in the top-k (duplicates), chunks without product name (prepend
  missing), header-only chunks (junk), language mismatch (EN question, DE docs).
- Retriever Playground: Source Recall, Context Recall, Context Precision (needs an expected
  answer per test question).
- Platform logs for build failures.

## 9. Content harmonization: what it is for

Harmonization converts documents (PDF, DOCX, MD, HTML) into a harmonized UDMO for the Content
Viewer, with optional AI summary/Q&A and engagement telemetry. It does **not** deduplicate,
extract metadata, or change chunking/embedding. Since the August 2026 Intelligent Context
bundle it is also the place where metadata maps to direct or related fields so citations
resolve to a harmonized source. Use it when users need to open the cited document in-app.

## 10. Order of work for a new project

1. Inventory and dedup the source (§2).
2. Create UDLO in the UI; re-fire notifications if files pre-date it (§3).
3. Generate metadata CSV, stream, DMO, mapping, relationship with UDMO as source (§4).
4. Create the index over REST with prepend + prefilters; read it back (§5).
5. Split no-text-layer PDFs into their own folder/UDLO and index them with the LLM parser.
6. NoCode retriever per index, Ensemble on top; Custom SQL when you need joins / source `WHERE` /
   verbatim columns (§6 / §6a).
7. Wire to the agent: **Retriever Action** if `InvocationTargetType` includes `retriever` (§6b);
   otherwise Prompt Builder (§7) or ADL + AQWK with dynamic pre-filters.
8. If using a prompt template, new version + `activeVersionIdentifier`; test with the generations
   API (§7).
9. Probe old vs new, then retire the old index and IC retriever.
10. For regulated short texts, follow §11a (structured DMO + Custom SQL + Knowledge Agent or
    Retriever Action + verbatim instructions); do not rely on Enterprise Knowledge Answers for
    exact wording.

## 11. Enterprise Knowledge in the service console (own run, manufacturer sandbox, 6–7 Nov 2026)

Order that worked, with Azure Blob files and Salesforce Knowledge as sources:

1. **Coworker first.** Setup → Enhanced Knowledge Settings → Set Up Enterprise Knowledge, step 1 links to the
   Coworker setup page. "Get Started" only shows the checklist; the toggle next to "Turn on Agentforce Coworker"
   runs setup (`../coworker-toolkit/ACCESS.md` §7).
2. **Step 2** "Turn on Enterprise Knowledge" (toggle → Turn On).
3. **Harmonization.** Data Cloud → Process & Enrich → Knowledge Harmonization (`/lightning/n/standard-UnstructuredData`,
   `verticalNav: harmonization`). New → pick the file UDMO (creates `<UDMO>_harmonized__dlm`) and
   `ssot__KnowledgeArticleVersion__dlm` (asks for a fallback layout and optional attachments; creates
   `KnowledgeAr_<n>_harmonized__dlm`). Run Now; status NOT_STARTED → SUCCESS within minutes. The harmonized file
   object keeps the original path in `OriginId__c`; relate it to the metadata DMO on that field.
4. **Searchable.** Setup → Search Manager → Configure Search Metadata → harmonized object → Searchable on. This
   creates a new default index `SearchResults_<hash>` (512 tokens, no overlap, no prepend, every file type). Untick
   non-content fields; set Title / Supporting / URL result fields.
   **The index belongs to Search Manager.** Switching Searchable off and on deletes it and creates another with a new
   name, which breaks any retriever built on it (own run, 2026-12-23). Give agents their own index.
5. **Data source.** Search Manager → Manage Data Sources → New → Data 360 → tick the harmonized objects → name.
   Without this group, query configurations list **0 objects** in the UI. A `SearchCustomization` deployed as metadata
   returned results without any recorded data-source step (own run, 2026-12-23, one sandbox).
6. **Query configuration.** Manage Custom Configurations → New → channel **Lightning Knowledge Component** → add the
   harmonized objects. The component property `searchConfigurationName` is required.
7. **Component.** `enterprise_knowledge_search:enterpriseKnowledgeSearchContainer` on the record page (properties:
   search configuration, max height, results per page, "Show Article Suggestions on Page Load").
8. **Agentforce Answers.** Einstein Search → Settings → "AI-Generated Search Answers from Data Cloud sources" on,
   **and** wizard step 6 "Show Agentforce Answers in Enterprise Knowledge Component" (paid feature dialog).
   Search Manager → Manage Search Answers is the older Einstein Search Answers and has no effect here.

What the rep gets: hybrid search over files and articles, Agentforce Answers with citations and "Show thinking",
results open in the Content Viewer as a console subtab, pop-out window.

Limits found:

- Search Manager always builds and owns its own index; a tuned custom index cannot be selected. Reuse of existing
  indexes is a large effort. Tuned indexes serve the
  AI features (Service Replies, email, Service Agent, recommendations) through retrievers and data libraries.
- The Content Viewer needs a real content type on the source blob. `application/octet-stream` (some upload
  pipelines' default) → "We can't show this content here" for every file, while search still works.
- Suggestions on page load work on cases; on voice calls they need "Agentforce Article Recommendations for
  Conversations" and a live transcript.
- Linking an external article to the record exists on cases only (`CaseRelHarmonizedContent`, related list
  Enterprise Knowledge Articles); voice calls have `LinkedArticles` for Salesforce Knowledge only.
- Harmonized Knowledge articles show the record ID as title in the result list, and the body is empty when the
  article type keeps it in a custom field (for example `Content__c`) that the CRM stream does not ingest: add the
  field to the Knowledge stream and map it to `ssot__ArticleContentText__c`.
- **Agentforce Answers paraphrases.** The EK result list can show exact snippets from a harmonized structured
  source, while the Answers box rewrites them. There is no prompt / Skills hook on the Search Agent path. For “quote exactly or not at all” (approved claims, labels,
  legal wording): Custom SQL retriever (§6a) → Prompt Builder template with a verbatim instruction → Knowledge
  Agent action. Keep the structured source in Search Manager so the **result list / Content Viewer** still show
  the stored text for the EK box.

### 11a. Regulated / approved claims as structured knowledge (own run, Nov 2026)

When the source of truth is a **matrix of approved short texts** (not PDFs):

1. Ingest into a structured DMO (CSV → data stream → DMO), one row per current claim version; mark superseded
   rows (`IsReplaced`) or omit them from the file.
2. Build a search index on that DMO (chunk the wording field; prepend claim ID / product; ≤10 filter fields).
3. Create a **Custom SQL** retriever (§6a) that filters `IsReplaced = false` and returns wording columns.
4. Ground a Knowledge Agent prompt on that retriever with a verbatim rule.
5. Optionally harmonize the DMO and add it to a Search Manager data source so the Enterprise Knowledge
   **search results** surface the same rows — knowing Answers may still paraphrase.

Do **not** flatten long PDF corpora into CSV for RAG (no file citations); that pattern is wrong for documents
(GOTCHAS). It is correct when the business object *is* the short approved string.

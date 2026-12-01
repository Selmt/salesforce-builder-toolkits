# Runbook: custom code chunker (Data 360 Code Extension Function)

Splits FAQ and heading-structured documents into **one Q&A (or one headed section) per chunk**
inside a Data 360 search index. Feature type `SearchIndexChunking`, version 1.1.

## What it does (v1.1)

| Topic | Behaviour |
|---|---|
| HTML entities | `html.unescape` up to twice per element (`&amp;#39;` becomes `'`). Safeguard only: the entities seen in the LLM output are added after retrieval (Connect API / Prompt Builder serialisation), so keep `decodeEntities()` in Apex |
| Section boundary | If Docling heading metadata exists in the document, only headings (and Markdown `#`) start a section. The `?` rule is off, so an answer line "Not sure? Contact Security." cannot split an answer |
| No heading metadata | Fallback: a short paragraph that **ends** with `?` |
| Multi-paragraph answers | Every element is split into paragraphs and then re-grouped, so a long answer, bullets or numbered steps stay with their question |
| Category headings (H1) | A heading with no body is a category. It is prepended to each Q&A below (`Passwords > How do I reset it?`) and never emitted alone |
| Intro text | Kept as its own chunk if at least 120 characters, otherwise dropped (title/banner). Same rule in every path |
| Long answers | Split at paragraph / sentence / word boundaries (max 1,800 characters, about 450 tokens); the question and category repeat on every piece |

Constants at the top of `templates/custom_code_chunker/entrypoint.py (copy to payload/entrypoint.py)`: `MAX_SECTION_CHARS`, `OVERLAP_CHARS`,
`INTRO_MIN_CHARS`, `MAX_QUESTION_CHARS`, `CATEGORY_SEPARATOR`.

## Layout

```
templates/custom_code_chunker/entrypoint.py (copy to payload/entrypoint.py)        the function (source of truth)
payload/config.json          {"entryPoint": "entrypoint.py"}
requirements.txt             no third-party packages
tests/test_chunker_local.py  local tests with a stubbed SDK (no org needed)
```

## Develop and test locally

```bash
python3 tests/test_chunker_local.py     # expects: ALL PASSED
```

The tests stub the `datacustomcode` classes, so they prove the splitting logic, not Docling's real
element metadata. Always compare a real index build against the document (below).

## Deploy (sandbox)

Prerequisites: Code Extension enabled in Data Cloud Setup, Python 3.11 venv with
`salesforce-data-customcode`, `sf` CLI authenticated to the target org.

```bash
source .venv/bin/activate
cd <project>/code-extensions/<function_name>
python3 tests/test_chunker_local.py
datacustomcode deploy --path payload --name <function_name> --version <x.y.z> \
  --description "Heading / Q&A chunker" --cpu-size CPU_L --sf-cli-org <org alias>
```

Wait until the function shows `Deployed` / `Active`. Then create a **new** search index from
`templates/search_index_custom_code_chunker.json` (chunking `custom_code`, `function_name` = the
function name) via `POST /ssot/search-index`, and wait for `runtimeStatus: READY`.

## Verify (every version)

1. Count chunks against the number of Q&As in the source (expect equal).
2. Spot-check: a multi-paragraph answer, an answer containing `?`, an H1 category, the intro.
3. No chunk without a question; no title-only chunk; no HTML entities.
4. Run 3 to 5 real questions through `hybrid_search` on old and new index; the right Q&A must be rank 1.

## Move to production

The function is not part of the sandbox metadata, so deploy it again in production from the same
source and version, then create the index there:

1. `git checkout <tag>` of the reviewed version.
2. `datacustomcode deploy ... --sf-cli-org <production alias>` (same name and version).
3. Create the search index in production from the saved config JSON, with the production source DMO.
4. Verify as above, then point the retriever and prompt template at the new index.

Not verified: whether a Code Extension Function can be packaged in a data kit or change set. Check
before promising a packaged deployment.

## Failure and rollback

- Never rebuild or edit the live index. Build a parallel index with the new version, test, then
  switch the retriever. Keep the previous index until the new one has run clean.
- A function error during indexing is a parsing/chunking failure for that file. Data 360 stops an
  index that fails more than 20 percent of a mini-batch (platform behaviour seen with parsers,
  not yet tested for Code Extension functions).
- To test the failure path in a sandbox: deploy a copy that raises for one file name, index two
  files, read the index status and chunk counts. Document the result here.
- Rollback = retriever back to the previous index. The function itself is pure and idempotent, so
  re-running the build is safe.

(Nov 2026, API v68.0; v1.1 verified with local tests only. Verify heading metadata with a real index build.)

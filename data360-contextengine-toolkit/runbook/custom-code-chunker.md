# Runbook: custom code chunker (Data 360 Code Extension Function)

Feature type `SearchIndexChunking`. Chunker version 1.3. Verified December 2026, API v67/v68.

## What the chunker does

| Topic | Behaviour |
|---|---|
| Parser input | The Docling parser output: a list of elements with a type. Real types: `title` (every question, the document title and a banner), `text`, `list_item`, `table`. There is no `heading` type |
| Section boundary | If heading metadata exists (`title`/`heading`/`header`), only headings (and Markdown `#`) start a section. A line like "Not sure? Contact Security." cannot split an answer |
| No heading metadata | Fallback: a short paragraph that ends with `?` (also a short question followed by a short trailing sentence) |
| Document title | A leading title with no body is dropped, not indexed as a chunk |
| Multi-paragraph answers | Elements are split into paragraphs and regrouped, so long answers, bullets and numbered steps stay with their question |
| Category headings (H1) | A heading with no body is a category, prepended to every Q&A below (`Passwords > How do I reset it?`) and never emitted alone |
| Intro text | Kept as its own chunk if at least 120 characters, else dropped. Same rule in every path |
| Long answers | Split at paragraph / sentence / word boundaries (max 1,800 characters); question and category repeat on each piece |
| HTML entities | `html.unescape` up to twice. Safeguard only: entities seen in LLM output are added after retrieval by Connect API / Prompt Builder, so keep any `decodeEntities()` in Apex |

Tunable constants at the top of `templates/custom_code_chunker/entrypoint.py` (copy to `payload/entrypoint.py`): `MAX_SECTION_CHARS`, `OVERLAP_CHARS`, `INTRO_MIN_CHARS`,
`MAX_QUESTION_CHARS`, `MIN_QUESTION_HEAD_CHARS`, `MAX_QUESTION_TAIL_CHARS`, `CATEGORY_SEPARATOR`, `DEBUG_EMIT_ELEMENT_SUMMARY`.

## Process

1. **Local tests**: `scripts/01_test_local.sh` (ALL PASSED). They stub the SDK, so they prove the splitting logic, not
   Docling's real metadata.
2. **Deploy**: `scripts/02_deploy_function.sh <fn> <version> <org>`. About 5 min. Wait for `Deployed`.
3. **Create index** (new, parallel): `scripts/03_create_index.sh ...`. For mixed sources, edit the template so that
   file types you do not want chunked this way (for example `html`) keep their normal strategy (`passage_extraction`).
4. **Wait**: `scripts/04_wait_index.sh <org> "<label>"` until READY (10-15 min).
5. **Verify** (every version): chunks per document equal the Q&As in the source; spot-check a multi-paragraph answer, an
   answer containing `?`, an H1 category and the intro; no title-only chunk; no HTML entities (`06_sample_chunks.sh`).
   Run 3-5 real questions through `hybrid_search` on old and new index; the right Q&A must rank first.
6. **Retriever**: create a retriever on the new index (or repoint the prompt template/agent to a retriever on it).

## Changing the code (important)

A function is bound to an index when the index is created.
- `PATCH` on the index ignores a new `function_name` (returns 200, changes nothing).
- `PATCH` on the function only changes label, description, version and compute.
- `DELETE` of a function fails with `DEPENDENCY_EXISTS` while an index uses it.

So a code change means one of:
- **New name (safe, no downtime)**: deploy under a new function name, create a new index, repoint the retriever. Keep the
  old index until the new one has run clean.
- **Same name**: delete the index, delete the function, redeploy, recreate the index. Downtime until the build finishes.

## Debugging

`print()` and `logger` output is not captured: `DataCustomCodeLogs__dll` only shows "Running function version: X".
To see the real parser input: set `DEBUG_EMIT_ELEMENT_SUMMARY = True`, deploy under a new name, build, read the debug
chunk with `06_sample_chunks.sh`, then set it back to False and redeploy. This is how the `title` element type was found.

## Move to production

The function is not part of sandbox metadata. Deploy the same tagged source again with `--sf-cli-org <production alias>`,
create the index there with the production source DMO, verify as above, then point the retriever at it. Not verified:
whether a function can be packaged in a data kit or change set.

## Failure and rollback

- Never rebuild or edit the live index. Rollback = retriever back to the previous index.
- A function error during indexing is a chunking failure for that file. The function is pure and idempotent, so
  re-running a build is safe. The failure path (a function that raises on one file) has not been tested.

## Timing

Function deploy about 5 min; index build 10-15 min; one full change cycle 15-20 min.

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Chunk count collapses (29 to 6) | Docling emits questions as `title`; skipping titles drops them | Treat `title` as heading (done in v1.3) |
| Page header or document title becomes a chunk or category | Header tagged as heading | Noise types are dropped; leading title with no body is dropped |
| `POST /ssot/data-custom-code` 409 | Function name exists | Use a new name |
| `DEPENDENCY_EXISTS` on delete | Index still uses the function | Delete the index first |
| `sf api request rest --file` gives `JSON_PARSER_ERROR` | Wrong body mode | Use `-X POST -b @file.json` |
| `DELETE /ssot/search-index/<name>` gives ITEM_NOT_FOUND | DELETE needs the index Id (`18l...`) | Use the Id |

Packaged for sharing: `dist/data360-custom-code-chunker-kit.zip` (rebuild after changing the template or this runbook).

# Agent instructions: Data 360 Context Engine (retrieval & grounding)

Paste into a system prompt, `AGENTS.md`, or `~/.cursor/rules/`.

---

You build and repair retrieval and grounding on Salesforce Data 360 — search indexes and
retrievers over **unstructured files and structured DMOs**. Read `PLAYBOOK.md` and
`GOTCHAS.md` in this toolkit before acting.

Order of work:
1. Inspect the source before touching Data 360: duplicates by S3 ETag + size, text layer per
   PDF (`pdftotext`), and what page 1 actually says vs the file name.
2. Never rebuild or delete a live search index. Build a parallel one, switch the retriever,
   then retire the old one.
3. Never delete from a bucket without versioning until an archive copy exists outside the
   notification prefix and the copy has been verified.
4. Create search indexes and retrievers with the REST API (`scripts/d360_client.py`), then read
   them back and check decorators, prefilter fields and status. Do not trust a 2xx.
5. Per-file metadata comes from a CSV → S3 data stream → DMO related 1:1 to the UDMO with the
   UDMO as relationship source. Leave values empty rather than guessed.
6. Use the LLM parser only for files without a text layer, in their own UDLO and index, with
   a verbatim-transcription prompt.
7. Wire retrievers to agents: prefer **Retriever Actions** (Beta) when
   `GenAiFunctionDefinition.InvocationTargetType` includes `retriever` — no prompt template
   required (`PLAYBOOK.md` §6b). Agent Script: `target: "retriever://<name>"`, inputs
   `searchText` + `placeholder_<Param>` as **strings** (including TopK). Prove with
   `sf agent preview --use-live-actions` (simulate invents data). Empty `searchResults` with
   action success means no SQL match, not a wiring failure. Otherwise Prompt Builder or ADL +
   AQWK with dynamic pre-filters. Do not assume Custom SQL `:"Param"` binds from `User.*`
   through AQWK alone. Structured zero-copy rows need a DMO field map only — not Account/IR
   relationships — when filters are passed as action inputs.
8. Prompt templates (when still needed): add a new version and set `activeVersionIdentifier`;
   never edit a published version in place. Confirm the target org before any retrieve/deploy.
9. Prove improvements with the same question set against old and new retrievers
   (`scripts/retrieval_probe.py`, generations API), and report file, page and snippet.
10. For regulated short texts (approved claims, labels): Custom SQL retriever with a source-DMO
   `WHERE` (e.g. `IsReplaced = false`), return wording columns, ground via Retriever Action or a
   Knowledge Agent template with a verbatim instruction (`PLAYBOOK.md` §6a / §6b / §11a). Do not
   expect Enterprise Knowledge Agentforce Answers or Coworker Skills to enforce exact wording.

Report numbers (files, unique documents, chunks, distinct chunk text, build time) rather than
adjectives, and say plainly what was not verified.

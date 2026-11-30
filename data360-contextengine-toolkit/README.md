# Data 360 Context Engine toolkit

Building and fixing retrieval and grounding on Salesforce Data 360 — the search-index /
retriever stack that feeds Prompt Builder, Agentforce, and Enterprise Knowledge:

- **Unstructured:** S3 / Azure files, Docling and LLM parser, Agentforce Data Libraries,
  Intelligent Context, ensembles
- **Structured:** DMO search indexes (e.g. approved claims), Custom SQL retrievers with
  joins and source `WHERE`, verbatim grounding for regulated short texts
- **Agent wiring:** Retriever Actions (Beta) — attach a retriever as an agent action without a
  prompt template; ADL + AQWK with dynamic filters; Prompt Builder when you still need one
- **Enterprise Knowledge:** harmonization, Search Manager limits, Agentforce Answers vs
  Knowledge Agent

Field-tested on a pharma corpus of ~23k documents and on structured approved-claims indexes;
Checked against guidance from the Data 360 product and engineering teams.

It covers the production retrieval
path: indexes, retrievers, data libraries, and EK.

Formerly `data360-unstructured-toolkit`.

## Contents

| File | What it is |
|---|---|
| [PLAYBOOK.md](PLAYBOOK.md) | End-to-end method, architecture, recommended settings, before/after numbers |
| [GOTCHAS.md](GOTCHAS.md) | Error text / symptom → cause → fix |
| [AGENT_INSTRUCTIONS.md](AGENT_INSTRUCTIONS.md) | Instruction text for an AI agent doing this work |
| [MCP_SETUP.md](MCP_SETUP.md) | REST client, Data 360 MCP, CLI, AWS, OCR setup |
| `scripts/` | `d360_client.py`, `s3_dedup_plan.py`, `s3_dedup_apply.py`, `retrieval_probe.py`, `prompt_template_add_version.py` |
| `templates/` | Search index (Docling / LLM parser with prepend, **custom code chunker** `SearchIndexChunking`), NoCode / Ensemble / Custom SQL retrievers (web images + structured claims + structured filter/aggregate for Retriever Actions), metadata S3 stream, UDMO→metadata relationship, verbatim LLM-parser prompt |
| `examples/pharma-document-rag/` | Worked example and the metadata extractor used there |

## Quick start

```bash
# 1. credentials (.env next to this folder): D360_<ORG>_INSTANCE_URL / _CLIENT_ID / _CLIENT_SECRET
python3 scripts/d360_client.py <org> GET "search-index?limit=50"

# 2. inspect and dedup the S3 source (dry plan first)
aws s3api list-objects-v2 --bucket <bucket> --prefix <prefix> \
  --query 'Contents[].{Key:Key,ETag:ETag,Size:Size,LastModified:LastModified}' > listing.json
python3 scripts/s3_dedup_plan.py listing.json --prefix <prefix> --out plan.json [--typed-prefix <brand>]

# 3. after creating metadata DMO + relationship, create the index from a filled template
python3 scripts/d360_client.py <org> POST search-index @templates/search_index_docling_prepend.json

# 4. compare retrieval
python3 scripts/retrieval_probe.py <org> --index <Index_Developer_Name> "<question>"
```


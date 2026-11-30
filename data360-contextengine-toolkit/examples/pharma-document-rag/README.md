# Worked example: pharma medical-information RAG (Oct 2026)

German product documents of a pharma brand at a pharma org (SmPC/Fachinformation,
patient leaflets, bioavailability study sheets, feeding-tube administration sheets, batch lists,
educational material) exported from a DAM into S3 and grounded into a Prompt Builder template for
a medical-information assistant.

| Step | Result |
|---|---|
| Source inventory | ~23k files → ~5.6k by name → ~2k unique by content (three naming schemes for the same PDF) |
| No text layer | ~50 PDFs (outlined print artwork, scans) moved to their own folder/UDLO |
| Metadata | `document_metadata.csv`, one row per unique PDF; product name 94%, document type 100% |
| Main index | Docling, section-aware 512/50, multilingual-e5-large, prepend `ChunkContext`; ~42k chunks, 93% distinct, READY in 17 min |
| Scanned index | LLM parser (Claude Sonnet 4.6) with verbatim prompt; ~600 chunks from all but one of the scanned files; prepend applied to ~97% |
| Retrieval | NoCode retriever per index + Ensemble (top 10); prompt template version switched to the ensemble |

`build_document_metadata.py` is the extractor used here. Its document-type rules and
product-name heuristics are specific to German pharmaceutical documents; adapt `TYPED`,
`TEXT_RULES`, `HEADER_RULES` and `NOT_A_SUBSTANCE` for other corpora. `--brand-marker` is the
brand token that appears in product names and in the DAM's typed file names
(`<marker>_<type>_<id>`); leave it empty if the corpus has no such token.

```bash
pdftotext -f 1 -l 2 -layout <pdf> <txt-dir>/<pdf name>.txt   # per file, via Python
python3 build_document_metadata.py --pdf-dir <pdfs> --txt-dir <txts> --out document_metadata.csv \
    --folder <UDLO folder> --brand-marker <BRAND>
```

"""
Data 360 Custom Code Extension — Heading / FAQ Q&A Chunker
==========================================================

Purpose
-------
Replaces Data 360's built-in `section_aware_chunking` (which packs multiple short
FAQ Q&As or short sections together up to `max_tokens`) with strict 1-heading /
1-Q&A-per-chunk splitting.

How it works
------------
1. Data 360 parses each document (e.g. Google Doc / DOCX / PDF via Docling) and
   invokes `function(request, runtime)` with a list of parsed elements (`request.input`).
2. Each element is inspected for section boundaries:
   - Docling heading metadata (`type` contains heading/header/title, or
     `text_as_html` starts with `<h1>`–`<h3>`), OR
   - A Markdown heading (`#`–`###`) or standalone FAQ question line (`?`).
3. Elements between two boundaries are grouped into a single section (one Q&A
   pair or one headed section), so sibling Q&As are never packed together.
4. Short document titles / preambles before the first question are skipped to
   avoid noisy title-only chunks (unless the document has no headings at all).
5. Any single section that exceeds `MAX_SECTION_CHARS` (~450 tokens, safely
   under `multilingual-e5-large`'s 512-token limit) is sub-split on natural
   boundaries (paragraphs -> newlines -> sentences -> words) with small overlap.
6. Prepend fields (e.g. document title) and source DMO citations (`page_number`,
   `source_dmo_fields`) are preserved on every emitted chunk.

Deployment notes
----------------
- Feature type: `SearchIndexChunking` (Data 360 Code Extension Function)
- Dependencies: Python standard library + `datacustomcode` SDK only (no extra
  PyPI packages required in `requirements.txt`).
- Wire into a Search Index via `templates/search_index_custom_code_chunker.json`.
"""

import logging
import re
from typing import List, Optional, Tuple

from datacustomcode.function import Runtime
from datacustomcode.function.feature_types.chunking import (
    ChunkType,
    SearchIndexChunkingV1Output,
    SearchIndexChunkingV1Request,
    SearchIndexChunkingV1Response,
)

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# Maximum characters per chunk (~450 tokens, keeping a safe margin below
# multilingual-e5-large's 512-token context window) and overlap used ONLY when
# an individual section/answer exceeds MAX_SECTION_CHARS.
MAX_SECTION_CHARS = 1800
OVERLAP_CHARS = 150

# Patterns to identify HTML headings (from Docling metadata) and Markdown headings.
HEADING_HTML_RE = re.compile(r"^\s*<h[1-3]\b", re.IGNORECASE)
MD_HEADING_RE = re.compile(r"^\s*#{1,3}\s+")


def _is_heading_metadata(metadata) -> bool:
    """Return True if Docling tagged this element as a heading (h1-h3 / header / title)."""
    if not metadata:
        return False

    # Check Docling's element type (handles both Enum values and plain strings).
    raw_type = getattr(metadata, "type", None)
    el_type = (getattr(raw_type, "value", raw_type) or "")
    el_type = str(el_type).strip().lower()
    if any(k in el_type for k in ("heading", "header", "title")):
        return True

    # Fallback: check HTML representation for <h1>, <h2>, <h3> tags.
    html_text = (getattr(metadata, "text_as_html", None) or "").strip()
    if html_text and HEADING_HTML_RE.match(html_text):
        return True

    return False


def _is_question_line(line: str) -> bool:
    """Return True if a short standalone line looks like a Markdown heading or FAQ question."""
    s = line.strip()
    if not s or len(s) > 160:
        return False

    # Markdown headings (#, ##, ###) always start a new section.
    if MD_HEADING_RE.match(s):
        return True

    # Standard FAQ question ending with '?'.
    if s.endswith("?"):
        return True

    # Question with trailing note, e.g. "Is it safe? (Updated)" — allow up to 2 periods
    # (e.g. abbreviations/numbers) while filtering out long multi-sentence paragraphs.
    if "?" in s and len(s) <= 140 and s.count(".") <= 2:
        return True

    return False


def _split_long_section(
    text: str, max_chars: int = MAX_SECTION_CHARS, overlap: int = OVERLAP_CHARS
) -> List[str]:
    """Sub-split a single section ONLY if it exceeds the embedding token cap.

    Prefers splitting on paragraph breaks, then newlines, then sentence endings,
    then word boundaries so answers are never cut mid-word.
    """
    text = text.strip()
    if len(text) <= max_chars:
        return [text] if text else []

    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = start + max_chars
        if end >= len(text):
            tail = text[start:].strip()
            if tail:
                chunks.append(tail)
            break

        # Search backwards inside the window for the cleanest break point
        # (requiring it to be past 40% of max_chars to avoid tiny fragments).
        window = text[start:end]
        bp = None
        for sep in ("\n\n", "\n", ". ", "? ", "! ", " "):
            idx = window.rfind(sep)
            if idx > max_chars * 0.4:
                bp = start + idx + len(sep)
                break
        if bp is None:
            bp = end

        piece = text[start:bp].strip()
        if piece:
            chunks.append(piece)

        # Advance with small overlap; guard against zero progress on very long tokens.
        start = max(bp - overlap, start + 1)

    return chunks


def _extract_citations(metadata) -> dict:
    """Carry forward source DMO fields and page number as chunk citations."""
    citations = {}
    if metadata and getattr(metadata, "source_dmo_fields", None):
        for key, value in metadata.source_dmo_fields.items():
            if value is not None:
                citations[key] = str(value)
    if metadata and getattr(metadata, "page_number", None) is not None:
        citations["page_number"] = str(metadata.page_number)
    return citations


def _prepend_prefix(metadata) -> str:
    """Build optional prepend header configured on the Search Index (e.g. document title)."""
    if not metadata or not getattr(metadata, "prepend", None):
        return ""
    parts = [str(p.value).strip() for p in metadata.prepend if getattr(p, "value", None)]
    return " | ".join(p for p in parts if p)


def _split_block_by_questions_or_headings(text: str) -> List[str]:
    """Split a single multi-paragraph text block into 1-Q&A / 1-heading sections.

    Used when the upstream parser sends an entire document (or page) as a single
    element containing double-newline-separated paragraphs instead of individual
    heading/paragraph elements.
    """
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", text) if p.strip()]
    if not paragraphs:
        return []

    sections: List[str] = []
    current: List[str] = []
    preamble: List[str] = []
    seen_heading = False

    for para in paragraphs:
        is_break = _is_question_line(para) or bool(MD_HEADING_RE.match(para))
        if is_break:
            # Flush the previous Q&A / section before starting the new one.
            if current:
                sections.append("\n\n".join(current))
                current = []
            seen_heading = True
            current.append(para)
        else:
            if not seen_heading:
                preamble.append(para)
            else:
                current.append(para)

    if current:
        sections.append("\n\n".join(current))

    if not sections and preamble:
        # Plain narrative document with no headings or questions — keep all content.
        sections.append("\n\n".join(preamble))
    elif preamble and sections:
        # Drop short document titles/headers before the first Q&A (noise),
        # but keep substantial introductory text (>250 chars) as its own chunk.
        pre_text = "\n\n".join(preamble)
        if len(pre_text) > 250:
            sections.insert(0, pre_text)

    return sections


def function(
    request: SearchIndexChunkingV1Request, runtime: Runtime
) -> SearchIndexChunkingV1Response:
    """Entrypoint invoked by Data 360 Search Index during custom chunking.

    Each heading or FAQ question + its full answer becomes its own chunk,
    without packing multiple Q&As together. Long sections (>1800 chars) are
    safely sub-split to stay within multilingual-e5-large's 512-token cap.
    """
    logger.info("custom_chunker received %d input elements", len(request.input))

    chunks: List[SearchIndexChunkingV1Output] = []
    seq_no = 1

    # Accumulate (section_text, first_element_metadata) tuples across input elements.
    grouped_sections: List[Tuple[str, Optional[object]]] = []
    cur_parts: List[str] = []
    cur_meta = None
    seen_heading = False
    preamble_parts: List[str] = []
    preamble_meta = None

    for doc in request.input:
        raw_text = (doc.text or "").strip()
        if not raw_text:
            continue

        meta = doc.metadata

        # Case 1: Upstream parser emitted a multi-paragraph block in one element.
        # Flush any in-progress section, then split the block internally.
        if "\n\n" in raw_text:
            if cur_parts:
                grouped_sections.append(("\n\n".join(cur_parts), cur_meta))
                cur_parts = []
                cur_meta = None
            for sec in _split_block_by_questions_or_headings(raw_text):
                grouped_sections.append((sec, meta))
            seen_heading = True
            continue

        # Case 2: Upstream parser emitted one element per heading / paragraph (Docling).
        is_break = _is_heading_metadata(meta) or _is_question_line(raw_text)
        if is_break:
            # Treat a short non-question title at the very top of the doc
            # as preamble so it doesn't become a standalone low-value chunk.
            if not seen_heading and len(raw_text) < 120 and not raw_text.endswith("?"):
                preamble_parts.append(raw_text)
                preamble_meta = preamble_meta or meta
                continue

            # Close out the previous Q&A section and start a new one.
            if cur_parts:
                grouped_sections.append(("\n\n".join(cur_parts), cur_meta))
                cur_parts = []
            seen_heading = True
            cur_parts.append(raw_text)
            cur_meta = meta
        else:
            # Body paragraph: attach to preamble if no heading seen yet, else to current section.
            if not seen_heading:
                preamble_parts.append(raw_text)
                preamble_meta = preamble_meta or meta
            else:
                cur_parts.append(raw_text)
                if cur_meta is None:
                    cur_meta = meta

    # Flush the final section.
    if cur_parts:
        grouped_sections.append(("\n\n".join(cur_parts), cur_meta))

    # Fallback for documents without any detected headings or questions.
    if not grouped_sections and preamble_parts:
        grouped_sections.append(("\n\n".join(preamble_parts), preamble_meta))

    # Emit SearchIndexChunkingV1Output objects with prepend fields, citations,
    # and safe sub-splitting for oversized sections.
    for sec_text, meta in grouped_sections:
        prefix = _prepend_prefix(meta)
        citations = _extract_citations(meta)
        for piece in _split_long_section(sec_text):
            final_text = f"{prefix}\n{piece}" if prefix else piece
            chunks.append(
                SearchIndexChunkingV1Output(
                    chunk_type=ChunkType.TEXT,
                    text=final_text.strip(),
                    seq_no=seq_no,
                    citations=citations,
                )
            )
            seq_no += 1

    logger.info("custom_chunker generated %d chunks", len(chunks))
    return SearchIndexChunkingV1Response(output=chunks)

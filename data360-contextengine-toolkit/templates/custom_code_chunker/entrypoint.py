"""
Data 360 Custom Code Extension — Heading / FAQ Q&A Chunker (`faq_h2_chunker`) v1.2
==================================================================================

Purpose
-------
Replaces Data 360's built-in `section_aware_chunking` (which packs several short
FAQ Q&As or sections together up to `max_tokens`) with 1 heading / 1 Q&A per chunk.

How it works
------------
1. Data 360 parses the document (Docling) and calls `function(request, runtime)`
   with parsed elements in `request.input`.
2. Every element is cleaned (`html.unescape`, up to twice, so `&amp;#39;` -> `'`)
   and split into paragraphs on blank lines. Lines inside one paragraph (bullet
   lists, numbered steps) stay together. So a multi-paragraph answer that arrives
   as ONE element is never separated from its question.
3. Section boundaries (one decision for the whole document):
   - If Docling heading metadata exists anywhere in the document (type heading /
     header / section_header, or `text_as_html` starting `<h1>`-`<h6>`), ONLY those
     headings (and Markdown `#` lines) start a new section. The "?" rule is OFF,
     so an answer line like "Not sure? Contact Security." can never split an answer.
   - If the document carries no heading metadata (plain text / flat export), fall
     back to short standalone paragraphs that END with "?".
4. Category headings: a heading with no body before the next heading is a
   category (e.g. an H1 "Passwords"). It is not emitted as a title-only chunk;
   it is prepended to every Q&A below it ("Passwords > How do I reset it?").
   Heading levels (h1-h6, `#`, `heading_2`) are used when known to close a category.
5. Intro text before the first heading is kept as its own chunk when it has at
   least `INTRO_MIN_CHARS` characters; shorter text (document title, banner) is
   dropped. Same rule in every code path.
6. A section longer than `MAX_SECTION_CHARS` (~450 tokens, below the 512-token cap
   of multilingual-e5-large) is split on paragraph / sentence / word boundaries and
   the question (with its category path) is repeated on every piece.
7. Prepend fields and citations (`page_number`, `source_dmo_fields`) are carried
   on every chunk.

Deployment: see README.md next to this file.
Dependencies: standard library + `datacustomcode` SDK only.
"""

import html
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

# ~450 tokens, safely below multilingual-e5-large's 512-token window.
MAX_SECTION_CHARS = 1800
OVERLAP_CHARS = 150
# Intro text before the first heading is kept only if at least this long.
INTRO_MIN_CHARS = 120
# Fallback "?" rule (documents without heading metadata): max question length.
MAX_QUESTION_CHARS = 160
# Separator between category and question in the chunk text.
CATEGORY_SEPARATOR = " > "

HEADING_HTML_RE = re.compile(r"^\s*<h([1-6])\b", re.IGNORECASE)
MD_HEADING_RE = re.compile(r"^\s*(#{1,6})\s+")
TYPE_LEVEL_RE = re.compile(r"(\d)")


# --------------------------------------------------------------------------- helpers
def _clean(text: str) -> str:
    """Decode HTML entities, up to twice (handles double encoding like `&amp;#39;`)."""
    for _ in range(2):
        decoded = html.unescape(text)
        if decoded == text:
            break
        text = decoded
    return text.replace("\xa0", " ").strip()


def _meta_type(metadata) -> str:
    raw = getattr(metadata, "type", None) if metadata else None
    return str(getattr(raw, "value", raw) or "").strip().lower()


NOISE_TYPE_KEYWORDS = ("page_header", "page-header", "pageheader", "page_footer", "page-footer",
                       "pagefooter", "footer", "footnote", "page_number")
BULLET_RE = re.compile(r"^\s*([\u00b7\u2022\u25cf\u25aa\u2023\-\*\u2013]|\d{1,2}[.)])\s+")


def _is_noise_metadata(metadata) -> bool:
    """Repeated page furniture (page header/footer, page numbers): never content, never a heading."""
    el_type = _meta_type(metadata)
    return any(k in el_type for k in NOISE_TYPE_KEYWORDS)


def _is_heading_metadata(metadata) -> bool:
    """True if Docling tagged this element as a heading (not a title, not page furniture)."""
    if not metadata or _is_noise_metadata(metadata):
        return False
    el_type = _meta_type(metadata)
    if "title" not in el_type and any(k in el_type for k in ("heading", "header")):
        return True
    html_text = (getattr(metadata, "text_as_html", None) or "").strip()
    return bool(HEADING_HTML_RE.match(html_text))


def _is_title_metadata(metadata) -> bool:
    return bool(metadata) and _meta_type(metadata) == "title"


def _heading_level(metadata, text: str) -> Optional[int]:
    """Heading level 1-6 if it can be determined, else None."""
    html_text = (getattr(metadata, "text_as_html", None) or "").strip() if metadata else ""
    m = HEADING_HTML_RE.match(html_text)
    if m:
        return int(m.group(1))
    m = MD_HEADING_RE.match(text)
    if m:
        return len(m.group(1))
    m = TYPE_LEVEL_RE.search(_meta_type(metadata))
    return int(m.group(1)) if m else None


def _is_plain_question(paragraph: str) -> bool:
    """Fallback rule for documents without heading metadata: short paragraph ending in '?'."""
    s = paragraph.strip()
    if BULLET_RE.match(s):  # list items ("· Did you click a link?") are answer content
        return False
    return bool(s) and "\n" not in s and len(s) <= MAX_QUESTION_CHARS and s.endswith("?")


def _split_long_text(text: str, max_chars: int, overlap: int = OVERLAP_CHARS) -> List[str]:
    """Split oversized text on paragraph -> line -> sentence -> word boundaries."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text] if text else []
    pieces: List[str] = []
    start = 0
    while start < len(text):
        end = start + max_chars
        if end >= len(text):
            tail = text[start:].strip()
            if tail:
                pieces.append(tail)
            break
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
            pieces.append(piece)
        start = max(bp - overlap, start + 1)  # always make progress
    return pieces


def _extract_citations(metadata) -> dict:
    citations = {}
    if metadata and getattr(metadata, "source_dmo_fields", None):
        for key, value in metadata.source_dmo_fields.items():
            if value is not None:
                citations[key] = str(value)
    if metadata and getattr(metadata, "page_number", None) is not None:
        citations["page_number"] = str(metadata.page_number)
    return citations


def _prepend_prefix(metadata) -> str:
    if not metadata or not getattr(metadata, "prepend", None):
        return ""
    parts = [str(p.value).strip() for p in metadata.prepend if getattr(p, "value", None)]
    return " | ".join(p for p in parts if p)


# --------------------------------------------------------------------------- core
# A paragraph: (text, metadata, is_heading, level)
_Para = Tuple[str, object, bool, Optional[int]]


def _flatten(request, type_counts=None) -> Tuple[List[_Para], bool]:
    """Turn parser elements into cleaned paragraphs; report whether headings exist."""
    paras: List[_Para] = []
    has_heading_meta = False
    for doc in request.input:
        raw = _clean(doc.text or "")
        if not raw:
            continue
        meta = doc.metadata
        if type_counts is not None:
            key = _meta_type(meta) or "none"
            type_counts[key] = type_counts.get(key, 0) + 1
        if _is_noise_metadata(meta):
            continue
        parts = [p.strip() for p in re.split(r"\n\s*\n+", raw) if p.strip()]
        # Heading metadata describes the whole element; trust it only for one-paragraph elements.
        element_is_heading = len(parts) == 1 and _is_heading_metadata(meta)
        if _is_title_metadata(meta) and len(parts) == 1:
            continue  # document title: not a section, not an answer
        for part in parts:
            md = bool(MD_HEADING_RE.match(part)) and "\n" not in part
            is_heading = element_is_heading or md
            has_heading_meta = has_heading_meta or is_heading
            level = _heading_level(meta if element_is_heading else None, part) if is_heading else None
            text = MD_HEADING_RE.sub("", part) if md else part
            paras.append((text, meta, is_heading, level))
    return paras, has_heading_meta


def _choose_heading_mode(paras: List[_Para]) -> bool:
    """Trust heading metadata only if it marks the questions.

    If the document has standalone question lines ("...?"), at least half of them must be
    tagged as headings. Otherwise the tags describe something else (title, page furniture,
    a few categories) and the question-line rule is used as well.
    """
    if not any(p[2] for p in paras):
        return False
    questions = [p for p in paras if _is_plain_question(p[0])]
    if not questions:
        return True
    return sum(1 for p in questions if p[2]) / len(questions) >= 0.5


def _build_sections(paras: List[_Para], heading_mode: bool):
    """Group paragraphs into sections. Returns (sections, intro_text, intro_meta).

    section = dict(heading, body[list], meta, path[list of category headings])
    """
    sections: List[dict] = []
    intro: List[str] = []
    intro_meta = None
    categories: List[Tuple[Optional[int], str]] = []  # category stack (level, text)
    cur: Optional[dict] = None

    def close_current():
        nonlocal cur
        if cur is None:
            return
        if cur["body"]:
            sections.append(cur)
        else:
            # Heading with no body = category: becomes context for what follows.
            lvl = cur["level"]
            while categories and (lvl is None or categories[-1][0] is None or categories[-1][0] >= lvl):
                categories.pop()
            categories.append((lvl, cur["heading"]))
        cur = None

    for text, meta, is_heading, level in paras:
        starts_section = is_heading if heading_mode else (is_heading or _is_plain_question(text))
        if starts_section:
            close_current()
            if level is not None:  # a new heading closes deeper/equal categories
                while categories and categories[-1][0] is not None and categories[-1][0] >= level:
                    categories.pop()
            cur = {"heading": text, "level": level, "body": [], "meta": meta,
                   "path": [c[1] for c in categories]}
        elif cur is None:
            intro.append(text)
            intro_meta = intro_meta or meta
        else:
            cur["body"].append(text)
    close_current()
    return sections, "\n\n".join(intro), intro_meta


def function(
    request: SearchIndexChunkingV1Request, runtime: Runtime
) -> SearchIndexChunkingV1Response:
    """Entrypoint invoked by the Data 360 Search Index during custom chunking."""
    logger.info("faq_h2_chunker received %d input elements", len(request.input))

    type_counts: dict = {}
    paras, _ = _flatten(request, type_counts)
    heading_mode = _choose_heading_mode(paras)
    sections, intro_text, intro_meta = _build_sections(paras, heading_mode=heading_mode)
    summary = "mode=%s sections=%d intro_chars=%d element_types=%s" % (
        "headings" if heading_mode else "question-lines", len(sections), len(intro_text), type_counts)
    logger.info(summary)
    print("faq_h2_chunker 1.2 " + summary)  # print() lands in DataCustomCodeLogs__dll

    chunks: List[SearchIndexChunkingV1Output] = []

    def emit(header: str, body: str, meta):
        prefix = _prepend_prefix(meta)
        citations = _extract_citations(meta)
        budget = max(MAX_SECTION_CHARS - len(header) - 2, MAX_SECTION_CHARS // 2)
        for piece in _split_long_text(body, budget) or [""]:
            text = "\n\n".join(x for x in (header, piece) if x)
            if prefix:
                text = f"{prefix}\n{text}"
            chunks.append(SearchIndexChunkingV1Output(
                chunk_type=ChunkType.TEXT, text=text.strip(),
                seq_no=len(chunks) + 1, citations=citations))

    # Intro: keep if substantial, in every code path (title-only banners are dropped).
    if intro_text and (len(intro_text) >= INTRO_MIN_CHARS or not sections):
        emit("", intro_text, intro_meta)

    for sec in sections:
        header = CATEGORY_SEPARATOR.join(sec["path"] + [sec["heading"]])
        emit(header, "\n\n".join(sec["body"]), sec["meta"])

    logger.info("faq_h2_chunker generated %d chunks", len(chunks))
    return SearchIndexChunkingV1Response(output=chunks)

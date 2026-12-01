"""
Data 360 Custom Code Extension — Heading / FAQ Q&A Chunker (`faq_h2_chunker`) v1.3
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
   - If Docling heading metadata exists anywhere in the document (type title / heading /
     section_header, or `text_as_html` starting `<h1>`-`<h6>`), ONLY those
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
# Minimum characters before the "?" for a "Question? Trailing sentence." line to count as a question
# ("Not sure? Contact Security." is an answer line, "Is this email safe? It was blocked." is a question).
MIN_QUESTION_HEAD_CHARS = 30
MAX_QUESTION_TAIL_CHARS = 100
# Set True to append ONE diagnostic chunk with the real element structure (types, lengths, heads).
# Use on a throwaway index only; set back to False before production.
DEBUG_EMIT_ELEMENT_SUMMARY = False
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
    """True if Docling tagged this element as a heading, section header or title.

    Verified on a real DOCX FAQ (Dec 2026): Docling emits every question as type "title",
    answers as "text", plus "list_item" and "table". There is no "heading" type.
    Page furniture (page header / footer) is excluded.
    """
    if not metadata or _is_noise_metadata(metadata):
        return False
    el_type = _meta_type(metadata)
    if any(k in el_type for k in ("heading", "header", "title")):
        return True
    html_text = (getattr(metadata, "text_as_html", None) or "").strip()
    return bool(HEADING_HTML_RE.match(html_text))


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
    """Question line for documents whose questions are not tagged as headings.

    True for a short single-line paragraph that
    - ends with "?" (after stripping Markdown emphasis / quotes), or
    - has a real question followed by one short trailing sentence:
      "Is this DocuSign email from Oracle safe? It was blocked as brand impersonation."
      The text before the last "?" must be at least MIN_QUESTION_HEAD_CHARS long, so answer
      lines like "Not sure? Contact Security." never split an answer.
    Bullet / numbered list items are answer content and never questions.
    """
    s = paragraph.strip()
    if not s or "\n" in s or len(s) > MAX_QUESTION_CHARS or BULLET_RE.match(s):
        return False
    s = s.strip("*_\"\u201c\u201d ")
    if s.endswith("?"):
        return True
    last = s.rfind("?")
    if last < 0:
        return False
    head, tail = s[: last + 1], s[last + 1:].strip()
    return (len(head) >= MIN_QUESTION_HEAD_CHARS and len(tail) <= MAX_QUESTION_TAIL_CHARS
            and tail.count(". ") == 0 and tail.count("?") == 0)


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
    sections = _drop_document_title(sections)
    return sections, "\n\n".join(intro), intro_meta


def _drop_document_title(sections: List[dict]) -> List[dict]:
    """Drop the document title + banner ("Security FAQ" / "Security knowledge base | FAQ").

    Only in question-style documents (at least half of the headings contain "?") and only for
    the first section when its heading has no "?" and its body is shorter than INTRO_MIN_CHARS.
    """
    if len(sections) < 2:
        return sections
    question_style = sum(1 for s in sections if "?" in s["heading"]) / len(sections) >= 0.5
    first = sections[0]
    if (question_style and "?" not in first["heading"] and len(first["heading"]) < 120
            and sum(len(b) for b in first["body"]) < INTRO_MIN_CHARS):
        return sections[1:]
    return sections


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
    print("faq_h2_chunker 1.3 " + summary)  # print() lands in DataCustomCodeLogs__dll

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

    if DEBUG_EMIT_ELEMENT_SUMMARY:
        lines = ["[DEBUG faq_h2_chunker] elements=%d paragraphs=%d mode=%s sections=%d types=%s" % (
            len(request.input), len(paras), "headings" if heading_mode else "question-lines",
            len(sections), type_counts)]
        for i, d in enumerate(request.input[:30]):
            lines.append("%d|%s|len=%d|nn=%s|%r" % (i, _meta_type(d.metadata) or "none", len(d.text or ""),
                                                   "\n\n" in (d.text or ""), (d.text or "")[:70]))
        chunks.append(SearchIndexChunkingV1Output(chunk_type=ChunkType.TEXT, text="\n".join(lines),
                                                  seq_no=len(chunks) + 1, citations={}))

    # Intro: keep if substantial, in every code path (title-only banners are dropped).
    if intro_text and (len(intro_text) >= INTRO_MIN_CHARS or not sections):
        emit("", intro_text, intro_meta)

    for sec in sections:
        header = CATEGORY_SEPARATOR.join(sec["path"] + [sec["heading"]])
        emit(header, "\n\n".join(sec["body"]), sec["meta"])

    logger.info("faq_h2_chunker generated %d chunks", len(chunks))
    return SearchIndexChunkingV1Response(output=chunks)

"""Local tests for payload/entrypoint.py (no Data 360 needed). Run: python3 tests/test_chunker_local.py"""
import sys
import types
from dataclasses import dataclass, field
from typing import Any, List, Optional

# ---- stub the datacustomcode SDK -------------------------------------------------
fc = types.ModuleType("datacustomcode.function.feature_types.chunking")


class ChunkType:
    TEXT = "text"


@dataclass
class Out:
    chunk_type: Any
    text: str
    seq_no: int
    citations: dict


@dataclass
class Resp:
    output: List[Out]


@dataclass
class Req:
    input: list


fc.ChunkType, fc.SearchIndexChunkingV1Output = ChunkType, Out
fc.SearchIndexChunkingV1Response, fc.SearchIndexChunkingV1Request = Resp, Req
fn = types.ModuleType("datacustomcode.function")
fn.Runtime = object
for name, mod in {"datacustomcode": types.ModuleType("datacustomcode"), "datacustomcode.function": fn,
                  "datacustomcode.function.feature_types": types.ModuleType("ft"),
                  "datacustomcode.function.feature_types.chunking": fc}.items():
    sys.modules[name] = mod

_root = __file__.rsplit("/tests/", 1)[0]
sys.path[:0] = [_root + "/payload", _root]  # payload/ in a project, template root in the toolkit
import entrypoint  # noqa: E402

entrypoint.DEBUG_EMIT_ELEMENT_SUMMARY = False  # tests count chunks; the debug chunk is tested separately


@dataclass
class Meta:
    type: Optional[str] = None
    text_as_html: Optional[str] = None
    page_number: Optional[int] = None
    source_dmo_fields: dict = field(default_factory=dict)
    prepend: list = field(default_factory=list)


@dataclass
class El:
    text: str
    metadata: Meta = field(default_factory=Meta)


def H(text, level=2):
    return El(text, Meta(type="heading", text_as_html=f"<h{level}>{text}</h{level}>"))


def P(text):
    return El(text, Meta(type="paragraph"))


def run(elements):
    return [c.text for c in entrypoint.function(Req(elements), None).output]


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"\n   {detail}"))
    if not cond:
        check.failed += 1


check.failed = 0

# 1. HTML decoding, single and double encoded
out = run([H("What&#39;s the policy?"), P("Don&amp;#39;t share it &amp; stay safe.")])
check("1 html unescape (single + double)", out == ["What's the policy?\n\nDon't share it & stay safe."], out)

# 2. '?' inside an answer must not split when heading metadata exists
out = run([H("Is it safe?"), P("Yes."), P("Not sure? Contact Security."), H("Next question?"), P("Answer 2.")])
check("2 '?' in answer does not split", len(out) == 2 and "Not sure? Contact Security." in out[0], out)

# 2b. flat doc without heading metadata: fallback on lines ending with '?'
out = run([P("How do I reset?"), P("Use the portal."), P("Not sure? Call us."), P("Who do I call?"), P("Security.")])
check("2b fallback ?-rule only for standalone '?' lines", len(out) == 2 and "Not sure? Call us." in out[0], out)

# 3. multi-paragraph answer arriving as ONE element, with bullets, stays with its question
answer = "Steps:\n- open portal\n- click reset\n- confirm\n\nThen wait five minutes.\n\nDone."
out = run([H("How do I reset?"), P(answer), H("Second?"), P("Short.")])
check("3 multi-paragraph answer joined to question",
      len(out) == 2 and out[0].startswith("How do I reset?") and "- click reset" in out[0] and "Done." in out[0], out)

# 3b. heading and answer arrive in the same element (markdown style)
out = run([El("## How do I reset?\n\nUse the portal.\n\n## Second?\n\nShort.")])
check("3b markdown block split", len(out) == 2 and out[0].startswith("How do I reset?"), out)

# 4. H1 category is prepended, not emitted as its own chunk; new category replaces old
out = run([H("Passwords", 1), H("How do I reset?", 2), P("Portal."), H("Can I reuse one?", 2), P("No."),
           H("Devices", 1), H("Is BYOD allowed?", 2), P("Yes.")])
check("4 category prepended, no title-only chunk",
      len(out) == 3 and out[0].startswith("Passwords > How do I reset?")
      and out[2].startswith("Devices > Is BYOD allowed?") and not any(o.strip() in ("Passwords", "Devices") for o in out), out)

# 5. intro handling: long kept, short title dropped (same behaviour in both modes)
intro = "This FAQ explains how employees should handle passwords, devices and incidents at the company. " * 2
out = run([P(intro), H("Q one?"), P("A.")])
check("5 long intro kept", len(out) == 2 and out[0].startswith("This FAQ"), out)
out = run([P("Security FAQ"), H("Q one?"), P("A.")])
check("5 short title dropped", len(out) == 1, out)

# 6. oversized answer: split, question repeated on every piece, never empty
long_answer = " ".join(f"Sentence number {i} explains the process." for i in range(200))
out = run([H("Long one?"), P(long_answer)])
check("6 long section split with question repeated", len(out) > 1 and all(o.startswith("Long one?") for o in out)
      and all(len(o) <= entrypoint.MAX_SECTION_CHARS + 50 for o in out), [len(o) for o in out])

# 7. no headings at all and no questions: whole text kept
out = run([P("Just a narrative paragraph."), P("Another one.")])
check("7 plain narrative kept", len(out) == 1 and "Another one." in out[0], out)

# 9. REGRESSION (sandbox, Dec 2026): repeated page header tagged as heading must not switch the
#    document into heading-only mode; questions are plain paragraphs ending in '?'
def PH(text):
    return El(text, Meta(type="page_header"))


els = [PH("Security knowledge base | Frequently asked questions"), P("Suspicious emails?"), P("Do not click."),
       PH("Security knowledge base | Frequently asked questions"), P("Who do I call?"), P("Security."),
       P("Can I use a USB stick?"), P("No.")]
out = run(els)
check("9 page header ignored, questions still split", len(out) == 3 and out[0].startswith("Suspicious emails?")
      and not any("Security knowledge base" in o for o in out), out)

# 9b. one stray heading (document title typed as heading) while questions are untagged -> question-line mode
els = [H("Employee FAQ", 1), P("How do I reset?"), P("Portal."), P("Who do I call?"), P("Security.")]
out = run(els)
check("9b stray heading does not swallow untagged questions (becomes category)", len(out) == 2
      and out[0].startswith("Employee FAQ > How do I reset?") and "Who do I call?" in out[1], out)

# 10. REGRESSION: bullet questions inside an answer are content, not boundaries or categories
els = [H("How do I assess a suspicious email?"), P("Ask yourself:"), P("\u00b7       Did you click a link?"),
       P("\u00b7       Do we have an agreement with this company?"), P("Then report it."),
       H("Next question?"), P("Answer.")]
out = run(els)
check("10 bullet questions stay in the answer", len(out) == 2 and "Did you click a link?" in out[0]
      and ">" not in out[0].split("\n")[0], out)
els = [P("How do I assess it?"), P("\u00b7       Did you click a link?"), P("\u00b7       Do we have an agreement?"),
       P("Report it."), P("Who do I call?"), P("Security.")]
out = run(els)
check("10b bullet questions in question-line mode", len(out) == 2 and out[0].startswith("How do I assess it?")
      and "Do we have an agreement?" in out[0], out)

# 11. REGRESSION: question followed by a trailing sentence (no '?' at the end) is still a question
q = "Is this DocuSign email from Oracle safe? It was blocked as brand impersonation."
out = run([P(q), P("It may be a filter."), P("Not sure? Contact Security."), P("Who handles this?"), P("IT.")])
check("11 'Question? Trailing sentence.' is a question, 'Not sure? Contact Security.' is not",
      len(out) == 2 and out[0].startswith(q) and "Not sure? Contact Security." in out[0], out)

# 12. markdown-bold questions
out = run([P("**How do I reset my password?**"), P("Portal."), P("**Who do I call?**"), P("IT.")])
check("12 bold questions", len(out) == 2, out)

# 13. debug summary chunk
entrypoint.DEBUG_EMIT_ELEMENT_SUMMARY = True
out = run([H("Q?"), P("A.")])
entrypoint.DEBUG_EMIT_ELEMENT_SUMMARY = False
check("13 debug chunk appended", len(out) == 2 and out[0].startswith("[DEBUG faq_h2_chunker]"), out)

# 14. REAL DOCLING STRUCTURE (sandbox, Dec 2026): questions are type "title", answers "text",
#     the first "title" is the document title followed by a banner "text" line.
def T(text):
    return El(text, Meta(type="title"))


def X(text):
    return El(text, Meta(type="text"))


els = [T("Security FAQ \u2013 Employee Facing"), X("Security knowledge base | Frequently asked questions"),
       T("I received a suspicious email. How do I know if it's phishing?"), X("Suspicious emails may contain links."),
       X("Do not click links."), El("\u00b7       Did you click a link?", Meta(type="list_item")),
       T("Is this DocuSign email from Oracle safe? It was blocked as brand impersonation."), X("It may be a filter."),
       T("Can I share a file with \"Anyone with the link\"?"), X("Do not use it for personal data. Not sure? Contact Security.")]
out = run(els)
check("14 real Docling structure: title=question, 3 chunks, doc title dropped",
      len(out) == 3 and out[0].startswith("I received a suspicious email") and "Did you click a link?" in out[0]
      and out[1].startswith("Is this DocuSign") and "Not sure? Contact Security." in out[2]
      and not any("Security FAQ" in o or "knowledge base" in o for o in out), out)

# 14b. same, with a genuine H1-like first title that is a category (no banner body)
els = [T("Passwords"), T("How do I reset?"), X("Portal."), T("Can I reuse one?"), X("No.")]
out = run(els)
check("14b category title kept as prefix", len(out) == 2 and out[0].startswith("Passwords > How do I reset?"), out)

# 8. empty input
check("8 empty input", run([]) == [])

print("\nFAILED: %d" % check.failed if check.failed else "\nALL PASSED")
sys.exit(1 if check.failed else 0)

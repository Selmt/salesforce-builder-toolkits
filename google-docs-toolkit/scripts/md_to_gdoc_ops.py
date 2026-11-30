#!/usr/bin/env python3
"""Turn a Markdown file into Google Docs edit operations, to rebuild an existing doc in place.

    python3 md_to_gdoc_ops.py doc.md --start 1 > ops.json

Output JSON:
  {"text_ops": [...],   # batch_update_doc operations: one insert_text, then styles (indices from --start)
   "tables": [{"index": int, "placeholder": str, "data": [[...]]}, ...]}   # bottom-up order

Apply: clear the doc body, run text_ops in one batch_update_doc, then for each table (already ordered
bottom-up) delete the placeholder text and call create_table_with_data at that index. Headings use named
styles, bullets become real lists, fenced code becomes Courier New lines with a grey highlight, **bold** and
`code` spans are styled. Indices are UTF-16 offsets, as the Docs API counts them.
"""
import argparse
import json
import re
import sys

CODE_BG = "#EEF1F5"


def u16(s):
    return len(s.encode("utf-16-le")) // 2


def inline(text):
    """Strip **bold** and `code` markers; return plain text and (kind, start, end) spans in UTF-16."""
    out, spans, i = "", [], 0
    for m in re.finditer(r"\*\*(.+?)\*\*|`([^`]+)`", text):
        out += text[i:m.start()]
        s = u16(out)
        inner = m.group(1) if m.group(1) is not None else m.group(2)
        out += inner
        spans.append(("bold" if m.group(1) is not None else "code", s, u16(out)))
        i = m.end()
    out += text[i:]
    return out.replace("\\", ""), spans


def build(md, start):
    lines = md.split("\n")
    text, ops, tables, bullets = "", [], [], []
    pos = lambda: start + u16(text)  # noqa: E731

    def para(t, style=None, spans=(), code=False, bullet=False):
        nonlocal text
        p0 = pos()
        plain, sp = inline(t) if not code else (t, [])
        text += plain + "\n"
        p1 = pos()
        if style:
            ops.append({"type": "update_paragraph_style", "start_index": p0, "end_index": p1, "named_style_type": style})
        for kind, s, e in list(sp) + list(spans):
            if e > s:
                if kind == "bold":
                    ops.append({"type": "format_text", "start_index": p0 + s, "end_index": p0 + e, "bold": True})
                else:
                    ops.append({"type": "format_text", "start_index": p0 + s, "end_index": p0 + e,
                                "font_family": "Courier New", "font_size": 10})
        if code and p1 - 1 > p0:
            ops.append({"type": "format_text", "start_index": p0, "end_index": p1 - 1,
                        "font_family": "Courier New", "font_size": 9, "background_color": CODE_BG})
        if bullet:
            bullets.append((p0, p1))

    i = 0
    buf = []

    def flush_para():
        if buf:
            joined = []
            for ln in buf:
                if ln.endswith("\\"):
                    joined.append(ln[:-1])
                    para(" ".join(joined))
                    joined = []
                else:
                    joined.append(ln)
            if joined:
                para(" ".join(joined))
            buf.clear()

    def flush_bullets():
        if bullets:
            ops.append({"type": "create_bullet_list", "start_index": bullets[0][0], "end_index": bullets[-1][1] - 1,
                        "list_type": "UNORDERED"})
            bullets.clear()

    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            flush_para(); flush_bullets()
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                para(lines[i], code=True)
                i += 1
            i += 1
            continue
        if ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s\-:|]+\|$", lines[i + 1]):
            flush_para(); flush_bullets()
            rows = [ln]
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i]); i += 1
            data = [[inline(c.strip())[0] for c in r.strip().strip("|").split("|")] for r in rows]
            ph = f"[[TABLE {len(tables) + 1}]]"
            tables.append({"index": pos(), "placeholder": ph, "data": data})
            para(ph)
            continue
        m = re.match(r"^(#{1,4}) (.*)", ln)
        if m:
            flush_para(); flush_bullets()
            para(m.group(2), {1: "TITLE", 2: "HEADING_1", 3: "HEADING_2", 4: "HEADING_3"}[len(m.group(1))])
            i += 1
            continue
        if ln.startswith("- "):
            flush_para()
            para(ln[2:], bullet=True)
            i += 1
            continue
        if ln.startswith("> "):
            flush_para(); flush_bullets()
            t = ln[2:]
            p0 = pos()
            para(t)
            ops.append({"type": "format_text", "start_index": p0, "end_index": pos() - 1, "background_color": "#FFF4E5"})
            i += 1
            continue
        if not ln.strip():
            flush_para(); flush_bullets()
            i += 1
            continue
        flush_bullets()
        buf.append(ln)
        i += 1
    flush_para(); flush_bullets()

    end = start + u16(text)
    reset = [{"type": "update_paragraph_style", "start_index": start, "end_index": end, "named_style_type": "NORMAL_TEXT"},
             {"type": "format_text", "start_index": start, "end_index": end, "bold": False, "italic": False,
              "font_family": "Arial", "font_size": 11}]
    text_ops = [{"type": "insert_text", "index": start, "text": text}] + reset + ops
    tables.reverse()
    return {"text_ops": text_ops, "tables": tables, "length": u16(text)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("markdown")
    ap.add_argument("--start", type=int, default=1)
    a = ap.parse_args()
    json.dump(build(open(a.markdown).read(), a.start), sys.stdout, ensure_ascii=False)

"""Convert a Markdown file to inline-styled HTML that survives Google Docs import.

Usage:
    python3 md_to_gdoc_html.py doc.md > doc.html
    python3 md_to_gdoc_html.py doc.md --note "Use of Data 360:" --note "Status:" > doc.html

Google Docs drops <style> blocks and default HTML spacing on import, so every element gets
its own inline style. Paragraphs that start with a bold --note label are rendered as a
shaded call-out box. Internal links (#anchors) are removed because the import strips them.
Horizontal rules are removed because the import puts each one inside the following heading,
which breaks table-of-contents links.
"""
import argparse
import re
import subprocess
import sys

STYLES = {
    "h1": "font-size:20pt;color:#032D60;margin:0 0 14pt 0;",
    "h2": "font-size:16pt;color:#0B5CAB;margin:26pt 0 10pt 0;",
    "h3": "font-size:13pt;color:#032D60;margin:20pt 0 8pt 0;",
    "h4": "font-size:11.5pt;color:#0B5CAB;margin:14pt 0 6pt 0;",
    "p": "margin:0 0 9pt 0;line-height:1.4;",
    "ul": "margin:0 0 10pt 0;",
    "ol": "margin:0 0 10pt 0;",
    "li": "margin:0 0 4pt 0;line-height:1.4;",
    "table": "border-collapse:collapse;width:100%;margin:6pt 0 14pt 0;",
    "th": "background:#DCE6F2;border:1px solid #A9B6C8;padding:5pt;",
    "td": "border:1px solid #A9B6C8;padding:5pt;",
    "blockquote": "background:#FFF4E5;border-left:4px solid #F59E0B;margin:6pt 0 12pt 0;padding:8pt 12pt;",
}
NOTE = "background:#EEF4FB;border-left:3px solid #0B5CAB;padding:5pt 9pt;margin:0 0 10pt 0;line-height:1.4;"
CODE_TABLE = "border-collapse:collapse;width:100%;margin:2pt 0 12pt 0;"
CODE_CELL = ("background:#F3F5F8;border:1px solid #D5DBE3;padding:6pt 8pt;"
             "font-family:'Courier New',monospace;font-size:9pt;line-height:1.3;")


def code_box(match):
    lines = match.group(1).rstrip("\n").split("\n")
    body = "<br />".join(re.sub(r"^( +)", lambda m: "&nbsp;" * len(m.group(1)), ln) for ln in lines)
    return f'<table style="{CODE_TABLE}"><tr><td style="{CODE_CELL}">{body}</td></tr></table>'


def convert(md_path, note_labels):
    html = subprocess.run(
        ["pandoc", md_path, "-f", "gfm", "-t", "html", "--wrap=none"],
        check=True, capture_output=True, text=True,
    ).stdout
    html = re.sub(r' id="[^"]*"', "", html)
    html = re.sub(r' type="1"', "", html)
    html = re.sub(r'<a href="#[^"]*">(.*?)</a>', r"\1", html)
    html = re.sub(r"<hr\s*/?>\n?", "", html)
    # Google Docs drops <pre> formatting; a shaded one-cell table keeps monospace, breaks and indents
    html = re.sub(r"<pre[^>]*><code[^>]*>(.*?)</code></pre>", code_box, html, flags=re.S)
    for label in note_labels:
        html = html.replace(f"<p><strong>{label}</strong>", f'<p style="{NOTE}"><strong>{label}</strong>')
    for tag, style in STYLES.items():
        html = html.replace(f"<{tag}>", f'<{tag} style="{style}">')
    html = re.sub(r"\n+", "\n", html)
    return f'<html><body style="font-family:Arial;font-size:11pt;">{html}</body></html>'


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("markdown")
    parser.add_argument("--note", action="append", default=[], help="bold paragraph label to render as a call-out")
    args = parser.parse_args()
    sys.stdout.write(convert(args.markdown, args.note))

#!/usr/bin/env python3
"""
Salesforce-branded rendering for PlantUML UML diagrams (component / sequence).
Injects sf_theme.puml (same folder), renders via Kroki, wraps the result with a
Panorama title bar + legend, and writes SVG and an editable .drawio built from the
rendered geometry. UML notation is PlantUML's own; only styling changes.

Usage: uml_beautify.py input.puml out_basename "Title" "Subtitle" [--hero ALIAS] [--legend component|sequence]
       [--legend-labels "existing=...,target=...,hero=..."]
Needs KROKI_URL (private Kroki) or KROKI_ALLOW_PUBLIC=1 for non-confidential diagrams.
"""
import argparse
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

WHITE, CB95, CB80, CB68 = "#FFFFFF", "#EAF5FE", "#90D0FE", "#00B3FF"
EB50, EB30, EB15, TEAL = "#066AFE", "#022AC0", "#001E5B", "#04E1CB"
FONT = "Salesforce Sans, Arial, Helvetica, sans-serif"
SVGNS = "http://www.w3.org/2000/svg"
LEFT, TITLE_H, GAP, LEGEND_H = 20, 96, 26, 64
LEGEND_LABELS = {"existing": "Existing component", "target": "Component to build", "hero": "Focus component"}


def themed_source(path, hero, kind="component"):
    theme = (Path(__file__).parent / "sf_theme.puml").read_text()
    src = Path(path).read_text()
    src = re.sub(r"^skinparam \w+ \{.*?\}\n", "", src, flags=re.S | re.M)
    src = re.sub(r"^skinparam (shadowing|defaultFontName|defaultFontSize)\b.*\n", "", src, flags=re.M)
    if hero:
        src = re.sub(r"(as %s)(\s*\n)" % re.escape(hero), (r"\1 #066AFE;line:022AC0;text:FFFFFF\2" if kind == "component" else r"\1 #066AFE\2"), src, count=1)
    return re.sub(r"(@startuml[^\n]*\n)", lambda m: m.group(1) + theme + "\n", src, count=1)


def kroki_url():
    url = os.environ.get("KROKI_URL")
    if url:
        return url.rstrip("/")
    if os.environ.get("KROKI_ALLOW_PUBLIC") == "1":
        return "https://kroki.io"
    raise SystemExit("Set KROKI_URL to a private Kroki (docker run -d -p 8000:8000 yuzutech/kroki -> "
                     "http://localhost:8000). The public kroki.io receives the full diagram source; "
                     "set KROKI_ALLOW_PUBLIC=1 only for non-confidential diagrams.")


def kroki(src):
    r = subprocess.run(["curl", "-s", "-w", "\n%{http_code}", "-X", "POST", "-H", "Content-Type: text/plain", "--data-binary", "@-",
                        kroki_url() + "/plantuml/svg"], input=src.encode(), capture_output=True, check=True)
    body, _, status = r.stdout.decode().rpartition("\n")
    if status != "200":
        raise SystemExit("Kroki %s: %s" % (status, body.strip()[:500]))
    return body


def panorama(width):
    return ('<path d="M %d 14 L %d 14 L %d %d Q %.1f %d %d %d Z" fill="url(#evening)"/>'
            % (LEFT, LEFT + width, LEFT + width, TITLE_H - 10, LEFT + width / 2, TITLE_H + 18, LEFT, TITLE_H - 10))


def legend(kind, W, y):
    out = ['<rect x="%d" y="%d" width="%d" height="44" rx="12" fill="%s"/>' % (LEFT, y, W - 2 * LEFT, CB95)]
    if kind == "component":
        items = [("comp", LEGEND_LABELS["existing"]), ("target", LEGEND_LABELS["target"]),
                 ("hero", LEGEND_LABELS["hero"]), ("dep", "Dependency / call"), ("async", "Asynchronous push-back")]
    else:
        items = [("sync", "Synchronous call"), ("ret", "Reply / return"), ("asyncm", "Asynchronous message"),
                 ("frag", "Combined fragment (alt / opt / par)")]
    iw = 300 if kind == "component" else 270
    x0 = (W - iw * len(items)) / 2
    cy = y + 22
    for n, (k, label) in enumerate(items):
        x = x0 + n * iw
        if k in ("comp", "target", "hero"):
            fill, stroke, sw = {"comp": (CB95, EB50, 1.6), "target": (WHITE, TEAL, 2.2), "hero": (EB50, EB30, 1.6)}[k]
            out.append('<rect x="%.1f" y="%.1f" width="36" height="22" rx="6" fill="%s" stroke="%s" stroke-width="%s"/>' % (x, cy - 11, fill, stroke, sw))
        elif k in ("dep", "sync"):
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.6"/><polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>'
                       % (x, cy, x + 30, cy, EB15, x + 36, cy, x + 27, cy - 4.5, x + 27, cy + 4.5, EB15))
        elif k in ("async", "ret"):
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.6" stroke-dasharray="5,4"/><polyline points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="none" stroke="%s" stroke-width="1.6"/>'
                       % (x, cy, x + 35, cy, EB15, x + 28, cy - 5, x + 36, cy, x + 28, cy + 5, EB15))
        elif k == "asyncm":
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.6"/><polyline points="%.1f,%.1f %.1f,%.1f" fill="none" stroke="%s" stroke-width="1.6"/>'
                       % (x, cy, x + 35, cy, EB15, x + 28, cy - 6, x + 36, cy, EB15))
        elif k == "frag":
            out.append('<rect x="%.1f" y="%.1f" width="36" height="22" fill="none" stroke="%s" stroke-width="1.4"/><path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="%s"/>'
                       % (x, cy - 11, EB30, x, cy - 11, x + 18, cy - 11, x + 18, cy - 4, x + 14, cy, EB30))
        out.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="11" font-weight="bold" fill="%s">%s</text>' % (x + 44, cy + 4, FONT, EB15, escape(label)))
    return "\n".join(out)


def compose(inner_svg, kind, title, subtitle, src_name):
    inner_svg = re.sub(r"<\?plantuml[^?]*\?>", "", inner_svg)
    # drop PlantUML's own warning banner if any
    inner_svg = re.sub(r'<rect[^>]*fill="#FFC"[^>]*/><text[^>]*monospace[^>]*>.*?</text>', "", inner_svg, flags=re.S)
    m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', inner_svg)
    iw, ih = float(m.group(1)), float(m.group(2))
    defs = re.search(r"<defs>(.*?)</defs>", inner_svg, re.S)
    inner_defs = defs.group(1) if defs else ""
    body = re.sub(r"<defs/>|<defs>.*?</defs>", "", inner_svg, flags=re.S)
    body = re.sub(r"^<svg[^>]*>", "", body.strip())
    body = re.sub(r"</svg>\s*$", "", body)
    W = int(max(iw + 2 * LEFT, 1300))
    top = TITLE_H + GAP
    H = int(top + ih + 20 + LEGEND_H)
    ox = (W - iw) / 2
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" version="1.1" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, H, W, H),
             '<defs><linearGradient id="evening" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="%s"/><stop offset="0.45" stop-color="%s"/><stop offset="0.8" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>%s</defs>'
             % (EB15, EB30, EB50, CB68, inner_defs),
             '<rect x="0" y="0" width="%d" height="%d" fill="%s"/>' % (W, H, WHITE),
             panorama(W - 2 * LEFT),
             '<text x="%d" y="52" font-family="%s" font-size="26" font-weight="bold" fill="%s" letter-spacing="-0.5">%s</text>' % (LEFT + 28, FONT, WHITE, escape(title)),
             '<text x="%d" y="76" font-family="%s" font-size="13" fill="%s">%s</text>' % (LEFT + 28, FONT, CB95, escape(subtitle)),
             '<g transform="translate(%.1f,%d)">%s</g>' % (ox, top, body),
             legend(kind, W, int(top + ih + 12)),
             '<text x="%d" y="%d" font-family="%s" font-size="10" fill="%s" text-anchor="end">UML 2 · source: %s</text>' % (W - LEFT, H - 4, FONT, EB30, escape(src_name)),
             "</svg>"]
    return "\n".join(parts), ox, top, W


# ---------- .drawio from PlantUML SVG geometry ----------

NUM = re.compile(r"-?\d+(?:\.\d+)?")


def bbox(group):
    xs, ys = [], []
    for el in group.iter():
        t = el.tag.split("}")[1]
        if t == "rect":
            x, y, w, h = (float(el.get(a)) for a in ("x", "y", "width", "height"))
            xs += [x, x + w]
            ys += [y, y + h]
        elif t in ("path", "polygon", "polyline"):
            nums = [float(n) for n in NUM.findall(el.get("d") or el.get("points") or "")]
            xs += nums[0::2]
            ys += nums[1::2]
        elif t == "ellipse":
            cx, cy, rx, ry = (float(el.get(a)) for a in ("cx", "cy", "rx", "ry"))
            xs += [cx - rx, cx + rx]
            ys += [cy - ry, cy + ry]
        elif t == "line":
            xs += [float(el.get("x1")), float(el.get("x2"))]
            ys += [float(el.get("y1")), float(el.get("y2"))]
    if not xs:
        return None
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def label(group):
    return "<br>".join(escape(t.text or "") for t in group.iter("{%s}text" % SVGNS) if (t.text or "").strip())


def cell(cid, value, style, x, y, w, h, parent="1"):
    return '<mxCell id="%s" value="%s" style="%s" vertex="1" parent="%s"><mxGeometry x="%.1f" y="%.1f" width="%.1f" height="%.1f" as="geometry"/></mxCell>' % (
        cid, escape(value, {'"': "&quot;"}), style, parent, x, y, w, h)


def edge(cid, value, style, pts, src=None, tgt=None):
    attrs = (' source="%s"' % src if src else "") + (' target="%s"' % tgt if tgt else "")
    mid = "".join('<mxPoint x="%.1f" y="%.1f"/>' % p for p in pts[1:-1])
    geo = '<mxGeometry relative="1" as="geometry"><mxPoint x="%.1f" y="%.1f" as="sourcePoint"/><mxPoint x="%.1f" y="%.1f" as="targetPoint"/>%s</mxGeometry>' % (
        pts[0][0], pts[0][1], pts[-1][0], pts[-1][1], '<Array as="points">%s</Array>' % mid if mid else "")
    return '<mxCell id="%s" value="%s" style="%s" edge="1" parent="1"%s>%s</mxCell>' % (cid, escape(value, {'"': "&quot;"}), style, attrs, geo)


def drawio(inner_svg, kind, ox, oy, title, subtitle, W, src_text, hero):
    root = ET.fromstring(re.sub(r"<\?plantuml[^?]*\?>", "", inner_svg))
    font = "fontFamily=Salesforce Sans;fontColor=%s;fontSize=12;fontStyle=1;html=1;whiteSpace=wrap;" % EB15
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>',
             cell("title", "%s<br><font style=\"font-size:13px\" color=\"%s\">%s</font>" % (escape(title), CB95, escape(subtitle)),
                  "rounded=1;arcSize=18;whiteSpace=wrap;html=1;fillColor=%s;gradientColor=%s;gradientDirection=east;strokeColor=none;fontColor=%s;fontFamily=Salesforce Sans;fontSize=24;fontStyle=1;align=left;spacingLeft=24;" % (EB15, EB50, WHITE),
                  LEFT, 14, W - 2 * LEFT, TITLE_H - 10)]
    groups = list(root.iter("{%s}g" % SVGNS))

    def shift(b):
        return b[0] + ox, b[1] + oy, b[2], b[3]

    if kind == "component":
        targets = set(re.findall(r"as (\w+)\s*<<target>>", src_text))
        for g in groups:
            cls = g.get("class")
            if cls not in ("cluster", "entity"):
                continue
            b = bbox(g)
            if not b:
                continue
            x, y, w, h = shift(b)
            alias = g.get("data-qualified-name", "").split(".")[-1]
            txt = label(g)
            if cls == "cluster":
                st = "shape=folder;tabWidth=%d;tabHeight=30;tabPosition=left;fillColor=%s;strokeColor=%s;strokeWidth=1.6;verticalAlign=top;align=left;spacingLeft=8;spacingTop=4;%s" % (
                    min(300, w - 20), WHITE, CB80, font.replace(EB15, EB30, 1))
            elif g.find(".//{%s}ellipse" % SVGNS) is not None and h > w:
                st = "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;fillColor=%s;strokeColor=%s;%s" % (CB95, EB15, font)
                h = min(h, 60)
            elif "database" in (g.get("data-qualified-name", "") + txt).lower() or len(g.findall(".//{%s}path" % SVGNS)) >= 2 and not g.findall(".//{%s}rect" % SVGNS):
                st = "shape=cylinder3;boundedLbl=1;size=10;fillColor=%s;strokeColor=%s;%s" % (CB95, EB30, font)
            else:
                if alias == hero:
                    colors = "fillColor=%s;strokeColor=%s;fontColor=%s;" % (EB50, EB30, WHITE)
                elif alias in targets:
                    colors = "fillColor=%s;strokeColor=%s;strokeWidth=2.2;" % (WHITE, TEAL)
                else:
                    colors = "fillColor=%s;strokeColor=%s;" % (CB95, EB50)
                st = "shape=component;align=center;spacingLeft=24;rounded=1;" + font + colors
            cells.append(cell(g.get("id"), txt, st, x, y, w, h))
        ids = {g.get("id") for g in groups if g.get("class") in ("cluster", "entity")}
        for n, g in enumerate(g for g in groups if g.get("class") == "link"):
            path = g.find("{%s}path" % SVGNS)
            if path is None:
                continue
            nums = [float(v) for v in NUM.findall(path.get("d"))]
            pts = [(nums[i] + ox, nums[i + 1] + oy) for i in range(0, len(nums) - 1, 2)]
            pts = [pts[0]] + pts[3:-1:3] + [pts[-1]] if len(pts) > 4 else pts
            dashed = "dasharray" in (path.get("style") or "")
            st = "endArrow=open;endFill=0;curved=1;strokeColor=%s;strokeWidth=1.6;fontFamily=Salesforce Sans;fontColor=%s;fontStyle=1;fontSize=11;html=1;%s" % (
                EB15, EB30, "dashed=1;" if dashed else "")
            s, t = g.get("data-entity-1"), g.get("data-entity-2")
            cells.append(edge("lnk%d" % n, label(g), st, pts, s if s in ids else None, t if t in ids else None))
    else:
        cells += sequence_cells(root, ox, oy, font)
    return '<mxfile host="diagram-beautifier"><diagram name="%s" id="uml"><mxGraphModel grid="1" gridSize="10" guides="1" page="0"><root>%s</root></mxGraphModel></diagram></mxfile>' % (
        escape(title, {'"': "&quot;"}), "".join(cells))


def sequence_cells(root, ox, oy, font):
    """Vector-faithful conversion of a PlantUML sequence SVG into editable draw.io shapes."""
    out, n = [], 0
    for el in root.iter():
        t = el.tag.split("}")[1]
        n += 1
        cid = "s%d" % n
        style_attr = (el.get("style") or "")
        stroke = re.search(r"stroke:(#[0-9A-Fa-f]{3,6})", style_attr)
        stroke = stroke.group(1) if stroke else "none"
        fill = el.get("fill") or "none"
        dashed = "dasharray" in style_attr
        if t == "rect":
            x, y, w, h = (float(el.get(a)) for a in ("x", "y", "width", "height"))
            if w < 1 or h < 1:
                continue
            rounded = "rounded=1;arcSize=%d;" % (40 if float(el.get("rx") or 0) > 0 else 0)
            out.append(cell(cid, "", "%sfillColor=%s;strokeColor=%s;%s" % (rounded, fill, stroke, "dashed=1;" if dashed else ""), x + ox, y + oy, w, h))
        elif t == "line":
            x1, y1, x2, y2 = (float(el.get(a)) + (ox if a[0] == "x" else oy) for a in ("x1", "y1", "x2", "y2"))
            out.append(edge(cid, "", "endArrow=none;html=1;strokeColor=%s;strokeWidth=1.5;%s" % (stroke, "dashed=1;" if dashed else ""), [(x1, y1), (x2, y2)]))
        elif t in ("polygon", "path", "polyline", "ellipse"):
            b = bbox(el)
            if not b or b[2] < 0.5 and b[3] < 0.5:
                continue
            if t == "polygon" and b[2] < 14 and b[3] < 14:
                pts = el.get("points")
                out.append(cell(cid, "", "shape=triangle;fillColor=%s;strokeColor=none;direction=%s;" % (fill, "east"), b[0] + ox, b[1] + oy, max(b[2], 2), max(b[3], 2)))
                continue
            if t == "ellipse":
                out.append(cell(cid, "", "ellipse;fillColor=%s;strokeColor=%s;" % (fill, stroke), b[0] + ox, b[1] + oy, b[2], b[3]))
            elif t == "path" and b[2] > 20 and b[3] > 20:
                out.append(cell(cid, "", "rounded=1;arcSize=10;fillColor=%s;strokeColor=%s;" % (fill, stroke), b[0] + ox, b[1] + oy, b[2], b[3]))
        elif t == "text" and (el.text or "").strip():
            x, y = float(el.get("x")) + ox, float(el.get("y")) + oy
            size = float(el.get("font-size") or 12)
            w = float(el.get("textLength") or len(el.text) * size * 0.55)
            bold = 1 if el.get("font-weight") in ("700", "bold") else 0
            out.append(cell(cid, el.text, "text;html=1;align=left;verticalAlign=bottom;spacing=0;fontFamily=Salesforce Sans;fontSize=%d;fontStyle=%d;fontColor=%s;" % (
                round(size), bold, el.get("fill") or EB15), x, y - size * 1.05, w + 4, size * 1.25))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("title")
    ap.add_argument("subtitle")
    ap.add_argument("--hero")
    ap.add_argument("--legend", default="component")
    ap.add_argument("--legend-labels", default="", help='e.g. "existing=Configured in org,target=To build,hero=<System> hub"')
    a = ap.parse_args()
    for pair in filter(None, a.legend_labels.split(",")):
        k, v = pair.split("=", 1)
        LEGEND_LABELS[k.strip()] = v.strip()
    src = themed_source(a.src, a.hero, a.legend)
    inner = kroki(src)
    if a.hero and a.legend == "sequence":
        def whiten(m):
            rx, rw = float(re.search(r'x="([\d.]+)"', m.group(1)).group(1)), float(re.search(r'width="([\d.]+)"', m.group(1)).group(1))

            def text(t):
                tx = float(re.search(r'x="([\d.]+)"', t.group(0)).group(1))
                return t.group(0).replace('fill="#001E5B"', 'fill="#FFFFFF"') if rx <= tx <= rx + rw else t.group(0)
            return m.group(1).replace("stroke:#066AFE", "stroke:#022AC0") + re.sub(r"<text[^>]*>[^<]*</text>", text, m.group(2))
        inner = re.sub(r'(<rect[^>]*fill="#066AFE"[^>]*/>)((?:<text[^>]*>[^<]*</text>)+)', whiten, inner)
    inner = re.sub(r'(<g class="cluster".*?</g>)', lambda m: m.group(1).replace("stroke:#022AC0", "stroke:#90D0FE"), inner, flags=re.S)
    if "Syntax Error" in inner:
        raise SystemExit("PlantUML syntax error")
    svg, ox, oy, W = compose(inner, a.legend, a.title, a.subtitle, Path(a.src).name)
    Path(a.out + ".svg").write_text(svg)
    clean = re.sub(r'<rect[^>]*fill="#FFC"[^>]*/><text[^>]*monospace[^>]*>.*?</text>', "", inner, flags=re.S)
    Path(a.out + ".drawio").write_text(drawio(clean, a.legend, ox, oy, a.title, a.subtitle, W, Path(a.src).read_text(), a.hero))


if __name__ == "__main__":
    main()

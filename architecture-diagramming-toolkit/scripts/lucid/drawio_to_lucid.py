#!/usr/bin/env python3
"""Convert diagram-beautifier .drawio files into Lucid Standard Import pages.

Keeps the drawio geometry (exact x/y), so no assisted layout is needed.

  drawio_to_lucid.py OUT.json TITLE=FILE.drawio [TITLE=FILE.drawio ...]

Mapping:
- text cells -> Lucid "text"; plain cells -> "rectangle"
- BPMN task/event/gateway/data/datastore -> Lucid BPMN shapes, labels below as text
- pools (swimlane + lanes inside) -> Lucid "swimLanes" with vertical header text
- loose triangle arrowheads are merged into the end style of the line they sit on
- edges with source/target -> attached connectors (elbow when the drawio had waypoints,
  curved when curved=1); edges without -> positioned straight segments
"""
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

TRANSPARENT = "#FFFFFF00"


def parse_style(s):
    out = {}
    for part in (s or "").split(";"):
        if not part:
            continue
        if "=" in part:
            k, v = part.split("=", 1)
            out[k] = v
        else:
            out["_" + part] = True
    return out


def color(v, default=None):
    if not v or v == "none":
        return default
    v = v.strip()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", v):
        v = "#" + "".join(c * 2 for c in v[1:])
    return v.upper() if re.fullmatch(r"#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?", v) else default


class _Html(HTMLParser):
    """Rewrite drawio label HTML to the subset Lucid accepts."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.stack = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "br":
            self.out.append("<br>")
            return
        if tag in ("b", "strong", "i", "em", "u"):
            self.out.append("<%s>" % tag)
            self.stack.append(tag)
            return
        if tag in ("font", "span"):
            css = []
            st = parse_css(a.get("style", ""))
            if a.get("color") or st.get("color"):
                c = color(a.get("color") or st.get("color"))
                if c:
                    css.append("color:" + c)
            fs = st.get("font-size")
            if fs:
                css.append("font-size:" + fs)
            if st.get("font-weight") in ("bold", "700"):
                css.append("font-weight:bold")
            if st.get("font-style") == "italic":
                css.append("font-style:italic")
            self.out.append('<span style="%s">' % ";".join(css) if css else "<span>")
            self.stack.append("span")
            return
        if tag in ("div", "p"):
            if self.out and self.out[-1] != "<br>":
                self.out.append("<br>")
            self.stack.append(None)
            return
        self.stack.append(None)

    def handle_endtag(self, tag):
        if tag == "br":
            return
        if self.stack:
            t = self.stack.pop()
            if t:
                self.out.append("</%s>" % t)

    def handle_data(self, data):
        self.out.append(html.escape(data.replace("​", ""), quote=False))


def parse_css(s):
    return {k.strip().lower(): v.strip() for k, v in
            (p.split(":", 1) for p in s.split(";") if ":" in p)}


def to_html(value, st, align=None):
    p = _Html()
    p.feed(value or "")
    p.close()
    body = "".join(p.out)
    body = re.sub(r"(<br>)+$", "", body)
    if not body.strip():
        return None
    fs = float(st.get("fontSize", 11))
    fstyle = int(st.get("fontStyle", 0) or 0)
    css = ["font-size:%gpx" % round(fs, 1), "text-align:%s" % (align or st.get("align", "center"))]
    fc = color(st.get("fontColor"))
    if fc:
        css.append("color:" + fc)
    if fstyle & 1:
        css.append("font-weight:bold")
    if fstyle & 2:
        css.append("font-style:italic")
    if fstyle & 4:
        body = "<u>%s</u>" % body
    return '<p style="%s">%s</p>' % (";".join(css), body)


def geom(c):
    g = c.find("mxGeometry")
    if g is None:
        return None
    return {k: float(g.get(k, 0)) for k in ("x", "y", "width", "height")}


def bbox(g, pad_w=0.0):
    return {"x": round(g["x"] - pad_w / 2, 1), "y": round(g["y"], 1),
            "w": round(max(g["width"] + pad_w, 1), 1), "h": round(max(g["height"], 1), 1)}


def box_style(st, fill_default=TRANSPARENT):
    stroke_c = color(st.get("strokeColor"), None)
    w = float(st.get("strokeWidth", 1))
    s = {"fill": {"type": "color", "color": color(st.get("fillColor"), fill_default)},
         "stroke": {"color": stroke_c or TRANSPARENT, "width": w if stroke_c else 0,
                    "style": dash_style(st)}}
    return s


def dash_style(st):
    if st.get("dashed") != "1":
        return "solid"
    pat = st.get("dashPattern", "")
    return "dotted" if pat.startswith("1 ") else "dashed"


ARROW = {"block": "arrow", "classic": "arrow", "open": "openArrow", "oval": "openCircle",
         "none": "none", None: "none"}


def end_style(kind, fill):
    s = ARROW.get(kind, "arrow")
    if kind == "oval" and fill == "1":
        s = "closedCircle"
    if kind == "block" and fill == "0":
        s = "hollowArrow"
    return s


def convert(path, page_id, title):
    root = ET.parse(path).getroot()
    cells = [c for c in root.iter("mxCell") if c.get("id") not in ("0", "1")]
    shapes, lines, ids = [], [], {}
    seq = [0]

    def nid(prefix):
        seq[0] += 1
        return "%s_%s%d" % (page_id, prefix, seq[0])

    # --- pools: swimlane cells; lanes are swimlanes geometrically inside another swimlane
    swim = [(c, parse_style(c.get("style")), geom(c)) for c in cells
            if parse_style(c.get("style")).get("_swimlane")]
    def inside(a, b):
        return (a["x"] >= b["x"] - 1 and a["y"] >= b["y"] - 1 and
                a["x"] + a["width"] <= b["x"] + b["width"] + 1 and
                a["y"] + a["height"] <= b["y"] + b["height"] + 1)
    pools = [s for s in swim if not any(o is not s and inside(s[2], o[2]) for o in swim)]
    handled = set()
    for c, st, g in pools:
        lanes = sorted([s for s in swim if s[0] is not c and inside(s[2], g)],
                       key=lambda s: s[2]["y"])
        handled.add(c.get("id"))
        sid = nid("pool")
        ids[c.get("id")] = sid
        if lanes and st.get("horizontal") == "0":
            # Lucid swimLanes: title bar = pool header, one row per lane
            lane_objs, total = [], 0.0
            for lc, lst, lg in lanes:
                handled.add(lc.get("id"))
                ids[lc.get("id")] = sid
                h = round(lg["height"], 1)
                total += h
                lane_objs.append({"title": html.unescape(re.sub("<[^>]+>", " ", lc.get("value") or "")).strip(),
                                  "width": h,
                                  "headerFill": color(lst.get("fillColor"), "#90D0FE"),
                                  "laneFill": color(lst.get("swimlaneFillColor"), "#FFFFFF")})
            b = bbox(g)
            b["h"] = round(total, 1)
            shapes.append({"id": sid, "type": "swimLanes", "boundingBox": b, "vertical": False,
                           "titleBar": {"height": float(st.get("startSize", 30)), "verticalText": True},
                           "lanes": lane_objs,
                           "_pool_title": c.get("value"), "_pool_fill": color(st.get("fillColor"), "#022AC0"),
                           "_pool_fc": color(st.get("fontColor"), "#FFFFFF")})
        else:
            shapes.append({"id": sid, "type": "rectangle", "boundingBox": bbox(g),
                           "style": box_style(st), "text": to_html(c.get("value"), st)})

    # --- arrowhead triangles, to be merged into lines
    tris = []
    for c in cells:
        st = parse_style(c.get("style"))
        if st.get("shape") == "triangle":
            g = geom(c)
            d = st.get("direction", "east")
            tip = ((g["x"] + g["width"], g["y"] + g["height"] / 2) if d == "east" else
                   (g["x"], g["y"] + g["height"] / 2) if d == "west" else
                   (g["x"] + g["width"] / 2, g["y"] + g["height"]) if d == "south" else
                   (g["x"] + g["width"] / 2, g["y"]))
            cen = (g["x"] + g["width"] / 2, g["y"] + g["height"] / 2)
            tris.append({"cell": c, "tip": tip, "cen": cen, "used": False, "st": st, "g": g})

    # --- vertices
    for c in cells:
        if c.get("id") in handled or c.get("edge") == "1" or c.get("vertex") != "1":
            continue
        st = parse_style(c.get("style"))
        g = geom(c)
        if g is None:
            continue
        shp = st.get("shape")
        val = c.get("value") or ""
        sid = nid("s")
        ids[c.get("id")] = sid
        below = None  # label rendered under the shape
        if shp == "triangle":
            continue  # handled with lines (unmatched ones are added later)
        if st.get("_text"):
            # tight single-line boxes: widen so a different font does not wrap
            al = st.get("align", "center")
            pad = max(g["width"] * 0.25, 12)
            b = bbox(g)
            if al == "left":
                b["w"] = round(b["w"] + pad, 1)
            elif al == "right":
                b["x"] = round(b["x"] - pad, 1); b["w"] = round(b["w"] + pad, 1)
            else:
                b = bbox(g, pad)
            t = to_html(val, st)
            if t:
                shapes.append({"id": sid, "type": "text", "boundingBox": b, "text": t})
            continue
        if shp == "mxgraph.bpmn.task2":
            shapes.append({"id": sid, "type": "bpmnActivity", "activityType": "task",
                           "boundingBox": bbox(g), "style": box_style(st, "#FFFFFF"),
                           "text": to_html(val, st)})
            continue
        if shp == "mxgraph.bpmn.event":
            outline = st.get("outline", "standard")
            group = "end" if outline == "end" else "start" if outline == "standard" else "intermediate"
            sym = st.get("symbol", "general")
            etype = {"general": "none", "message": "message", "timer": "timer", "signal": "signal",
                     "error": "error", "terminate": "terminate", "conditional": "conditional"}.get(sym, "none")
            shapes.append({"id": sid, "type": "bpmnEvent", "eventGroup": group, "eventType": etype,
                           "boundingBox": bbox(g), "style": box_style(st, "#FFFFFF")})
            below = val
        elif shp == "mxgraph.bpmn.gateway2":
            gt = {"exclusive": "exclusive", "parallel": "parallel", "inclusive": "inclusive",
                  "eventBased": "eventBased", "complex": "complex"}.get(st.get("gwType"), "none")
            shapes.append({"id": sid, "type": "bpmnGateway", "gatewayType": gt,
                           "boundingBox": bbox(g), "style": box_style(st, "#FFFFFF")})
            below = val
        elif shp == "mxgraph.bpmn.data":
            shapes.append({"id": sid, "type": "bpmnDataObject", "dataType": "none",
                           "boundingBox": bbox(g), "style": box_style(st, "#FFFFFF")})
            below = val
        elif shp == "datastore":
            shapes.append({"id": sid, "type": "bpmnDataStore", "boundingBox": bbox(g),
                           "style": box_style(st, "#FFFFFF")})
            below = val
        elif shp == "cylinder3":
            shapes.append({"id": sid, "type": "database", "boundingBox": bbox(g),
                           "style": box_style(st, "#FFFFFF"), "text": to_html(val, st)})
        elif shp == "partialRectangle":
            # BPMN text annotation: left bracket in drawio
            shapes.append({"id": sid, "type": "bpmnTextAnnotation", "boundingBox": bbox(g),
                           "style": box_style(st), "text": to_html(val, st, "left")})
        elif shp == "umlActor":
            x, y, w, h = g["x"], g["y"], g["width"], g["height"]
            sc = color(st.get("strokeColor"), "#001E5B")
            head = min(w, h * 0.28)
            shapes.append({"id": sid, "type": "circle",
                           "boundingBox": {"x": round(x + (w - head) / 2, 1), "y": round(y, 1), "w": head, "h": head},
                           "style": {"fill": {"type": "color", "color": color(st.get("fillColor"), "#FFFFFF")},
                                     "stroke": {"color": sc, "width": 1.5, "style": "solid"}}})
            cx = x + w / 2
            for (x1, y1, x2, y2) in ((cx, y + head, cx, y + h * 0.65), (x, y + h * 0.42, x + w, y + h * 0.42),
                                     (cx, y + h * 0.65, x, y + h), (cx, y + h * 0.65, x + w, y + h)):
                lines.append(pos_line(nid("a"), (x1, y1), (x2, y2), sc, 1.5, "solid", "none", "none"))
            below = val
        elif shp == "folder":
            # package boundary: frame + tab title, kept behind its contents
            tabw = float(st.get("tabWidth", 200)); tabh = float(st.get("tabHeight", 30))
            sc = color(st.get("strokeColor"), "#90D0FE")
            sw = float(st.get("strokeWidth", 1))
            shapes.append({"id": sid, "type": "rectangle",
                           "boundingBox": {"x": round(g["x"], 1), "y": round(g["y"] + tabh, 1),
                                           "w": round(g["width"], 1), "h": round(g["height"] - tabh, 1)},
                           "style": {"fill": {"type": "color", "color": color(st.get("fillColor"), TRANSPARENT)},
                                     "stroke": {"color": sc, "width": sw, "style": "solid"}}})
            shapes.append({"id": nid("tab"), "type": "rectangle",
                           "boundingBox": {"x": round(g["x"], 1), "y": round(g["y"], 1), "w": tabw, "h": tabh},
                           "style": {"fill": {"type": "color", "color": color(st.get("fillColor"), "#FFFFFF")},
                                     "stroke": {"color": sc, "width": sw, "style": "solid"}},
                           "text": to_html(val, st, "left")})
        else:
            # rectangle, ellipse, component and anything else
            typ = "circle" if st.get("_ellipse") else "rectangle"
            item = {"id": sid, "type": typ, "boundingBox": bbox(g),
                    "style": box_style(st, TRANSPARENT if typ == "rectangle" else "#FFFFFF")}
            if st.get("gradientColor") and color(st.get("fillColor")):
                item["style"]["fill"]["color"] = mix(color(st["fillColor"]), color(st["gradientColor"]))
            t = to_html(val, st)
            if t:
                item["text"] = t
            fc = color(st.get("fontColor"))
            if fc and t:
                item["style"]["textColor"] = fc
            shapes.append(item)
        if below:
            t = to_html(below, st, "center")
            if t:
                lw = max(100.0, g["width"] + 64)
                shapes.append({"id": nid("lbl"), "type": "text",
                               "boundingBox": {"x": round(g["x"] + g["width"] / 2 - lw / 2, 1),
                                               "y": round(g["y"] + g["height"] + 2, 1),
                                               "w": round(lw, 1), "h": 40},
                               "text": t})

    # --- edges
    for c in cells:
        if c.get("edge") != "1":
            continue
        st = parse_style(c.get("style"))
        g = c.find("mxGeometry")
        sp = g.find('mxPoint[@as="sourcePoint"]') if g is not None else None
        tp = g.find('mxPoint[@as="targetPoint"]') if g is not None else None
        pts = [(float(p.get("x")), float(p.get("y"))) for p in g.findall("Array/mxPoint")] if g is not None else []
        sc = color(st.get("strokeColor"), "#001E5B")
        w = float(st.get("strokeWidth", 1))
        ds = dash_style(st)
        e1 = end_style(st.get("startArrow"), st.get("startFill"))
        e2 = end_style(st.get("endArrow", "classic"), st.get("endFill"))
        label = to_html(c.get("value"), {**st, "align": "center"}) if c.get("value") else None
        src, tgt = ids.get(c.get("source")), ids.get(c.get("target"))
        p1 = (float(sp.get("x")), float(sp.get("y"))) if sp is not None else None
        p2 = (float(tp.get("x")), float(tp.get("y"))) if tp is not None else None
        if src and tgt:
            line = {"id": nid("l"), "lineType": "curved" if st.get("curved") == "1" else
                    ("elbow" if pts else "straight"),
                    "endpoint1": {"type": "shapeEndpoint", "style": e1, "shapeId": src},
                    "endpoint2": {"type": "shapeEndpoint", "style": e2, "shapeId": tgt},
                    "stroke": {"color": sc, "width": w, "style": ds}}
            sb, tb = find_box(shapes, src), find_box(shapes, tgt)
            if p1 and p2 and sb and tb and st.get("curved") != "1":
                line["endpoint1"]["position"] = rel(p1, sb)
                line["endpoint2"]["position"] = rel(p2, tb)
            if label:
                line["text"] = [{"text": label, "position": 0.5, "side": "middle"}]
            lines.append(line)
            continue
        if not (p1 and p2):
            continue
        poly = [p1] + pts + [p2]
        # merge a triangle sitting on either end of the polyline
        for end in (0, -1):
            if (e2 if end == -1 else e1) != "none":
                continue
            px, py = poly[end]
            for t in tris:
                if not t["used"] and abs(t["cen"][0] - px) <= 8 and abs(t["cen"][1] - py) <= 3:
                    t["used"] = True
                    poly[end] = t["tip"]
                    if end == -1:
                        e2 = "arrow"
                    else:
                        e1 = "arrow"
                    break
        for i in range(len(poly) - 1):
            first, last = i == 0, i == len(poly) - 2
            ln = pos_line(nid("l"), poly[i], poly[i + 1], sc, w, ds,
                          e1 if first else "none", e2 if last else "none")
            if label and i == (len(poly) - 2) // 2:
                ln["text"] = [{"text": label, "position": 0.5, "side": "middle"}]
            lines.append(ln)

    # unmatched triangles (legend glyphs): draw as a short arrow
    for t in tris:
        if t["used"]:
            continue
        g = t["g"]
        d = t["st"].get("direction", "east")
        y = g["y"] + g["height"] / 2
        a, b = ((g["x"], y), (g["x"] + g["width"], y)) if d == "east" else ((g["x"] + g["width"], y), (g["x"], y))
        lines.append(pos_line(nid("t"), a, b, color(t["st"].get("fillColor"), "#001E5B"), 1.5, "solid", "none", "arrow"))

    for s in shapes:
        if s.get("text") is None:
            s.pop("text", None)
    return {"id": page_id, "title": title, "shapes": shapes, "lines": lines}


def mix(a, b):
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02X%02X%02X" % tuple((x + y) // 2 for x, y in zip(ca, cb))


def find_box(shapes, sid):
    for s in shapes:
        if s["id"] == sid:
            return s["boundingBox"]
    return None


def rel(p, b):
    clamp = lambda v: round(min(1.0, max(0.0, v)), 3)
    return {"x": clamp((p[0] - b["x"]) / b["w"]), "y": clamp((p[1] - b["y"]) / b["h"])}


def pos_line(lid, a, b, col, w, ds, s1, s2):
    return {"id": lid, "lineType": "straight",
            "endpoint1": {"type": "positionEndpoint", "style": s1, "position": {"x": round(a[0], 1), "y": round(a[1], 1)}},
            "endpoint2": {"type": "positionEndpoint", "style": s2, "position": {"x": round(b[0], 1), "y": round(b[1], 1)}},
            "stroke": {"color": col, "width": w, "style": ds}}


def main():
    out = sys.argv[1]
    pages = []
    for i, arg in enumerate(sys.argv[2:], 1):
        title, path = arg.split("=", 1)
        pages.append(convert(path, "p%d" % i, title))
    for p in pages:
        for s in p["shapes"]:
            for k in [k for k in s if k.startswith("_")]:
                del s[k]
    doc = {"version": 1, "pages": pages}
    with open(out, "w") as fh:
        json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
    for p in pages:
        print("%-45s shapes=%4d lines=%4d" % (p["title"][:45], len(p["shapes"]), len(p["lines"])))
    print("bytes", len(json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()))


if __name__ == "__main__":
    main()

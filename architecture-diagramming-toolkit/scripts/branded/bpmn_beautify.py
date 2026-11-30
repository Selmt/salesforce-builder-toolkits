#!/usr/bin/env python3
"""
Render a BPMN 2.0 file (with DI) into a Salesforce-branded SVG and an editable .drawio,
keeping strict BPMN notation. Geometry comes from the BPMN DI, so semantics are preserved.

Usage: bpmn_beautify.py input.bpmn out_basename "Title" "Subtitle" [HERO_ID,HERO_ID...]
(hero = the AI step(s) rendered in solid Electric Blue; default T_Generate)
"""
import sys
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

NS = {
    "bpmn": "http://www.omg.org/spec/BPMN/20100524/MODEL",
    "bpmndi": "http://www.omg.org/spec/BPMN/20100524/DI",
    "dc": "http://www.omg.org/spec/DD/20100524/DC",
    "di": "http://www.omg.org/spec/DD/20100524/DI",
}

# Salesforce brand palette (diagram-beautifier quick-reference)
WHITE = "#FFFFFF"
CB95 = "#EAF5FE"
CB80 = "#90D0FE"
CB68 = "#00B3FF"
EB50 = "#066AFE"
EB30 = "#022AC0"
EB15 = "#001E5B"
TEAL = "#04E1CB"
FONT = "Salesforce Sans, Arial, Helvetica, sans-serif"

TITLE_H = 96
TOP = TITLE_H + 34
LEFT = 20
LEGEND_H = 70
HERO_IDS = {"T_Generate"}


def q(tag):
    p, t = tag.split(":")
    return "{%s}%s" % (NS[p], t)


def wrap(text, max_chars):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= max_chars:
            cur = (cur + " " + w).strip()
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def text_block(x, y, w, h, text, size=10.5, color=EB15, weight="bold", anchor="middle", max_chars=None, valign="middle"):
    if not text:
        return ""
    max_chars = max_chars or max(6, int(w / (size * 0.56)))
    lines = wrap(text, max_chars)
    lh = size * 1.22
    total = lh * len(lines)
    if valign == "middle":
        y0 = y + (h - total) / 2 + size * 0.9
    else:
        y0 = y + size
    tx = x + w / 2 if anchor == "middle" else x
    out = []
    for i, line in enumerate(lines):
        out.append(
            '<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" font-weight="%s" fill="%s" text-anchor="%s">%s</text>'
            % (tx, y0 + i * lh, FONT, size, weight, color, anchor, escape(line))
        )
    return "\n".join(out)


def shadow_rect(x, y, w, h, rx):
    return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s" fill-opacity="0.10"/>' % (x + 1.5, y + 3, w, h, rx, EB15)


def rounded_path(pts, r=8):
    if len(pts) < 2:
        return ""
    d = "M %.1f %.1f" % pts[0]
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        d1 = max(1e-6, ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5)
        d2 = max(1e-6, ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5)
        rr = min(r, d1 / 2, d2 / 2)
        ax, ay = x1 - (x1 - x0) / d1 * rr, y1 - (y1 - y0) / d1 * rr
        bx, by = x1 + (x2 - x1) / d2 * rr, y1 + (y2 - y1) / d2 * rr
        d += " L %.1f %.1f Q %.1f %.1f %.1f %.1f" % (ax, ay, x1, y1, bx, by)
    d += " L %.1f %.1f" % pts[-1]
    return d


def arrowhead(p_from, p_to, filled=True, color=EB15, size=10):
    (x0, y0), (x1, y1) = p_from, p_to
    L = max(1e-6, ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    bx, by = x1 - ux * size, y1 - uy * size
    px, py = -uy * size * 0.5, ux * size * 0.5
    pts = "%.1f,%.1f %.1f,%.1f %.1f,%.1f" % (x1, y1, bx + px, by + py, bx - px, by - py)
    if filled:
        return '<polygon points="%s" fill="%s"/>' % (pts, color)
    return '<polyline points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="none" stroke="%s" stroke-width="1.6"/>' % (
        bx + px, by + py, x1, y1, bx - px, by - py, color)


def envelope(cx, cy, filled, color):
    w, h = 16, 11
    x, y = cx - w / 2, cy - h / 2
    fill = color if filled else WHITE
    line = WHITE if filled else color
    return ('<rect x="%.1f" y="%.1f" width="%d" height="%d" rx="1.5" fill="%s" stroke="%s" stroke-width="1.4"/>'
            '<polyline points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="none" stroke="%s" stroke-width="1.4"/>'
            % (x, y, w, h, fill, color, x, y, cx, cy + 1, x + w, y, line))


def user_marker(x, y, color):
    return ('<circle cx="%.1f" cy="%.1f" r="3.2" fill="none" stroke="%s" stroke-width="1.3"/>'
            '<path d="M %.1f %.1f Q %.1f %.1f %.1f %.1f" fill="none" stroke="%s" stroke-width="1.3"/>'
            % (x + 7, y + 6, color, x + 1.5, y + 15, x + 7, y + 8.5, x + 12.5, y + 15, color))


def service_marker(x, y, color):
    cx, cy = x + 7, y + 8
    teeth = ""
    for i in range(8):
        import math
        a = math.pi * 2 * i / 8
        teeth += '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (
            cx + 4.2 * math.cos(a), cy + 4.2 * math.sin(a), cx + 6.6 * math.cos(a), cy + 6.6 * math.sin(a), color)
    return teeth + '<circle cx="%.1f" cy="%.1f" r="4.4" fill="none" stroke="%s" stroke-width="1.5"/><circle cx="%.1f" cy="%.1f" r="1.6" fill="%s"/>' % (
        cx, cy, color, cx, cy, color)


def main():
    global HERO_IDS
    src, out_base, title, subtitle = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    if len(sys.argv) > 5:
        HERO_IDS = set(sys.argv[5].split(","))
    root = ET.parse(src).getroot()
    elements = {}
    for el in root.iter():
        if el.get("id"):
            elements[el.get("id")] = el
    names = {i: (e.get("name") or "") for i, e in elements.items()}
    texts = {}
    for ta in root.iter(q("bpmn:textAnnotation")):
        t = ta.find(q("bpmn:text"))
        texts[ta.get("id")] = t.text if t is not None else ""

    global TOP
    min_y = min(float(b.get("y")) for b in root.iter(q("dc:Bounds")))
    TOP = TITLE_H + 34 - min_y
    shapes, edges = [], []
    plane = root.find(".//" + q("bpmndi:BPMNPlane"))
    for s in plane.findall(q("bpmndi:BPMNShape")):
        b = s.find(q("dc:Bounds"))
        lb = s.find(q("bpmndi:BPMNLabel") + "/" + q("dc:Bounds"))
        shapes.append({
            "id": s.get("bpmnElement"),
            "x": float(b.get("x")) + LEFT, "y": float(b.get("y")) + TOP,
            "w": float(b.get("width")), "h": float(b.get("height")),
            "label": None if lb is None else (float(lb.get("x")) + LEFT, float(lb.get("y")) + TOP, float(lb.get("width")), float(lb.get("height"))),
        })
    for e in plane.findall(q("bpmndi:BPMNEdge")):
        pts = [(float(w.get("x")) + LEFT, float(w.get("y")) + TOP) for w in e.findall(q("di:waypoint"))]
        lb = e.find(q("bpmndi:BPMNLabel") + "/" + q("dc:Bounds"))
        edges.append({
            "id": e.get("bpmnElement"), "pts": pts,
            "label": None if lb is None else (float(lb.get("x")) + LEFT, float(lb.get("y")) + TOP, float(lb.get("width")), float(lb.get("height"))),
        })

    def kind(i):
        return elements[i].tag.split("}")[1]

    maxx = max(s["x"] + s["w"] for s in shapes) + LEFT
    maxy = max(s["y"] + s["h"] for s in shapes)
    W, H = int(maxx + 20), int(maxy + 30 + LEGEND_H)

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, H, W, H)]
    svg.append('''<defs>
<linearGradient id="evening" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="%s"/><stop offset="0.45" stop-color="%s"/><stop offset="0.8" stop-color="%s"/><stop offset="1" stop-color="%s"/>
</linearGradient>
<linearGradient id="morning" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>
<filter id="shadow" x="-15%%" y="-15%%" width="130%%" height="140%%">
<feGaussianBlur in="SourceAlpha" stdDeviation="3" result="blur"/><feOffset in="blur" dx="0" dy="2" result="ob"/>
<feComponentTransfer in="ob" result="ob2"><feFuncA type="linear" slope="0.14"/></feComponentTransfer>
<feMerge><feMergeNode in="ob2"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
</defs>''' % (EB15, EB30, EB50, CB68, CB80, CB95))
    svg.append('<rect x="0" y="0" width="%d" height="%d" fill="%s"/>' % (W, H, WHITE))

    # Panorama title bar (one curved side: arched bottom edge)
    tw = W - 2 * LEFT
    svg.append('<path d="M %d %d L %d %d L %d %d Q %d %d %d %d Z" fill="url(#evening)"/>' % (
        LEFT, 14, LEFT + tw, 14, LEFT + tw, TITLE_H - 10, LEFT + tw / 2, TITLE_H + 18, LEFT, TITLE_H - 10))
    svg.append('<text x="%d" y="%d" font-family="%s" font-size="26" font-weight="bold" fill="%s" letter-spacing="-0.5">%s</text>' % (LEFT + 28, 52, FONT, WHITE, escape(title)))
    svg.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>' % (LEFT + 28, 76, FONT, CB95, escape(subtitle)))

    sorted_shapes = sorted(shapes, key=lambda s: {"participant": 0, "lane": 1}.get(kind(s["id"]), 2))
    lane_index = 0
    for s in sorted_shapes:
        k, i = kind(s["id"]), s["id"]
        x, y, w, h = s["x"], s["y"], s["w"], s["h"]
        if k == "participant":
            black_box = elements[i].get("processRef") is None
            svg.append(shadow_rect(x, y, w, h, 14))
            svg.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="14" fill="%s" stroke="%s" stroke-width="1.5" />' % (
                x, y, w, h, "url(#morning)" if black_box else WHITE, EB30))
            if black_box:
                svg.append(text_block(x, y, w, h, names[i], size=15, color=EB15))
            else:
                svg.append('<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" fill="%s"/>' % (
                    x + 14, y, x + 30, y, x + 30, y + h, x + 14, y + h, x, y + h, x, y + h - 14, x, y + 14, x, y, x + 14, y, EB30))
                svg.append('<text transform="translate(%.1f,%.1f) rotate(-90)" font-family="%s" font-size="13" font-weight="bold" fill="%s" text-anchor="middle">%s</text>' % (
                    x + 20, y + h / 2, FONT, WHITE, escape(names[i])))
        elif k == "lane":
            fill = CB95 if lane_index % 2 == 0 else WHITE
            lane_index += 1
            svg.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="%s" stroke-width="1"/>' % (x, y, w, h, fill, CB80))
            svg.append('<rect x="%.1f" y="%.1f" width="30" height="%.1f" fill="%s"/>' % (x, y, h, CB80))
            lines = wrap(names[i], max(8, int((h - 12) / 6.6)))
            for n_line, line in enumerate(lines[:2]):
                svg.append('<text transform="translate(%.1f,%.1f) rotate(-90)" font-family="%s" font-size="12" font-weight="bold" fill="%s" text-anchor="middle">%s</text>' % (
                    x + 19 + (n_line - (len(lines[:2]) - 1) / 2) * 13, y + h / 2, FONT, EB15, escape(line)))

    for e in edges:
        k = kind(e["id"])
        pts = e["pts"]
        if k == "sequenceFlow":
            svg.append('<path d="%s" fill="none" stroke="%s" stroke-width="2"/>' % (rounded_path(pts[:-1] + [pts[-1]]), EB15))
            svg.append(arrowhead(pts[-2], pts[-1], True, EB15))
        elif k == "messageFlow":
            svg.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.6" stroke-dasharray="7,4"/>' % (rounded_path(pts), EB30))
            svg.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="%s" stroke-width="1.5"/>' % (pts[0][0], pts[0][1], WHITE, EB30))
            svg.append(arrowhead(pts[-2], pts[-1], False, EB30, 11))
        elif k in ("association",):
            svg.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.6" stroke-dasharray="2,3"/>' % (rounded_path(pts), TEAL))
        elif k in ("dataInputAssociation", "dataOutputAssociation"):
            svg.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.5" stroke-dasharray="2,3"/>' % (rounded_path(pts), EB30))
            svg.append(arrowhead(pts[-2], pts[-1], False, EB30, 9))
        if e["label"] and names.get(e["id"]):
            lx, ly, lw, lh = e["label"]
            label = names[e["id"]]
            mc = 40 if (len(label) <= 22 and lw >= 70) else None
            svg.append(text_block(lx - 6, ly - 2, lw + 12, lh + 4, label, size=10.5, color=EB30, weight="bold", max_chars=mc))

    for s in sorted_shapes:
        k, i = kind(s["id"]), s["id"]
        x, y, w, h = s["x"], s["y"], s["w"], s["h"]
        el = elements[i]
        if k in ("userTask", "serviceTask", "task"):
            hero = i in HERO_IDS
            fill, stroke, tcol = (EB50, EB30, WHITE) if hero else (CB95, EB50, EB15)
            svg.append(shadow_rect(x, y, w, h, 12))
            svg.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="12" fill="%s" stroke="%s" stroke-width="1.6"/>' % (x, y, w, h, fill, stroke))
            svg.append(user_marker(x + 6, y + 5, tcol) if k == "userTask" else service_marker(x + 6, y + 5, tcol))
            svg.append(text_block(x + 3, y + 15, w - 6, h - 17, names[i], size=10, color=tcol, max_chars=int((w - 6) / 5.3)))
        elif k in ("startEvent", "endEvent"):
            cx, cy, r = x + w / 2, y + h / 2, w / 2
            msg = el.find(q("bpmn:messageEventDefinition")) is not None
            if k == "startEvent":
                svg.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="2"/>' % (cx, cy, r, WHITE, EB50))
                if msg:
                    svg.append(envelope(cx, cy, False, EB50))
            else:
                svg.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="4"/>' % (cx, cy, r - 1.5, WHITE, EB15))
                if msg:
                    svg.append(envelope(cx, cy, True, EB15))
        elif k == "exclusiveGateway":
            cx, cy = x + w / 2, y + h / 2
            svg.append('<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s" stroke="%s" stroke-width="2" stroke-linejoin="round"/>' % (
                cx, y, x + w, cy, cx, y + h, x, cy, WHITE, EB50))
            d = 9
            svg.append('<path d="M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" stroke="%s" stroke-width="3.5" stroke-linecap="round"/>' % (
                cx - d, cy - d, cx + d, cy + d, cx + d, cy - d, cx - d, cy + d, EB15))
        elif k == "dataStoreReference":
            ry = 7
            svg.append('<path d="M %.1f %.1f L %.1f %.1f A %.1f %.1f 0 0 0 %.1f %.1f L %.1f %.1f A %.1f %.1f 0 0 0 %.1f %.1f Z" fill="%s" stroke="%s" stroke-width="1.6"/>' % (
                x, y + ry, x, y + h - ry, w / 2, ry, x + w, y + h - ry, x + w, y + ry, w / 2, ry, x, y + ry, CB95, EB30))
            svg.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s" stroke="%s" stroke-width="1.6"/>' % (x + w / 2, y + ry, w / 2, ry, CB80, EB30))
        elif k == "dataObjectReference":
            f = 10
            svg.append('<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z M %.1f %.1f L %.1f %.1f L %.1f %.1f" fill="%s" stroke="%s" stroke-width="1.6" stroke-linejoin="round"/>' % (
                x, y, x + w - f, y, x + w, y + f, x + w, y + h, x, y + h, x + w - f, y, x + w - f, y + f, x + w, y + f, CB95, EB30))
        elif k == "textAnnotation":
            svg.append('<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f" fill="none" stroke="%s" stroke-width="2.5" stroke-linecap="round"/>' % (
                x + 12, y, x, y, x, y + h, x + 12, y + h, TEAL))
            svg.append(text_block(x + 8, y, w - 8, h, texts.get(i, ""), size=10.5, color=EB15, weight="bold", anchor="start", max_chars=int((w - 10) / 5.6)))
        if s["label"] and k not in ("participant", "lane", "userTask", "serviceTask", "task", "textAnnotation"):
            lx, ly, lw, lh = s["label"]
            lx, lw = lx - 8, lw + 16
            min_x = LEFT + 40 + 30 + 34
            if lx < min_x:
                lw, lx = lw - (min_x - lx), min_x
            svg.append(text_block(lx, ly, lw, lh, names[i], size=10.5, color=EB15, weight="bold"))

    # Legend
    ly = H - LEGEND_H + 18
    items = [("user", "User task (agent)"), ("service", "Service task (system)"), ("hero", "AI generation step"),
             ("seq", "Sequence flow"), ("msg", "Message flow"), ("data", "Data association"), ("note", "Compliance rule")]
    present = {kind(e["id"]) for e in edges} | {kind(sh["id"]) for sh in shapes}
    needs = {"msg": "messageFlow", "data": ("dataInputAssociation", "dataOutputAssociation"), "note": "textAnnotation",
             "user": "userTask", "service": "serviceTask"}
    items = [it for it in items if it[0] not in needs or
             (present & set(needs[it[0]] if isinstance(needs[it[0]], tuple) else (needs[it[0]],)))]
    items = [it for it in items if it[0] != "hero" or HERO_IDS & {sh["id"] for sh in shapes}]
    item_w = 190
    x0 = (W - item_w * len(items)) / 2
    svg.append('<rect x="%d" y="%d" width="%d" height="%d" rx="12" fill="%s"/>' % (LEFT, ly - 14, W - 2 * LEFT, 46, CB95))
    for n, (key, label) in enumerate(items):
        x = x0 + n * item_w
        yy = ly + 8
        if key in ("user", "service", "hero"):
            fill, stroke, col = (EB50, EB30, WHITE) if key == "hero" else (CB95, EB50, EB15)
            svg.append('<rect x="%.1f" y="%.1f" width="34" height="24" rx="6" fill="%s" stroke="%s" stroke-width="1.4"/>' % (x, yy - 12, fill, stroke))
            svg.append(user_marker(x + 2, yy - 11, col) if key == "user" else service_marker(x + 2, yy - 11, col))
        elif key == "seq":
            svg.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (x, yy, x + 30, yy, EB15) + arrowhead((x, yy), (x + 34, yy), True, EB15))
        elif key == "msg":
            svg.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.6" stroke-dasharray="7,4"/>' % (x + 4, yy, x + 34, yy, EB30) +
                       '<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="%s" stroke-width="1.5"/>' % (x + 4, yy, WHITE, EB30) + arrowhead((x, yy), (x + 34, yy), False, EB30, 10))
        elif key == "data":
            svg.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.5" stroke-dasharray="2,3"/>' % (x, yy, x + 34, yy, EB30) + arrowhead((x, yy), (x + 34, yy), False, EB30, 9))
        elif key == "note":
            svg.append('<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f" fill="none" stroke="%s" stroke-width="2.5"/>' % (x + 12, yy - 11, x, yy - 11, x, yy + 11, x + 12, yy + 11, TEAL))
        svg.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="11" font-weight="bold" fill="%s">%s</text>' % (x + 42, yy + 4, FONT, EB15, escape(label)))

    svg.append('<text x="%d" y="%d" font-family="%s" font-size="10" fill="%s" text-anchor="end">BPMN 2.0 · source: %s</text>' % (
        W - LEFT, H - 6, FONT, EB30, escape(src.split("/")[-1])))
    svg.append("</svg>")
    open(out_base + ".svg", "w").write("\n".join(svg))

    write_drawio(out_base + ".drawio", elements, names, texts, shapes, edges, kind, title, subtitle, W)


def write_drawio(path, elements, names, texts, shapes, edges, kind, title, subtitle, W):
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    cells.append('<mxCell id="title" value="%s" style="rounded=1;arcSize=18;whiteSpace=wrap;html=1;fillColor=%s;gradientColor=%s;gradientDirection=east;strokeColor=none;fontColor=%s;fontFamily=Salesforce Sans;fontSize=24;fontStyle=1;align=left;spacingLeft=24;verticalAlign=middle;shadow=1;" vertex="1" parent="1"><mxGeometry x="%d" y="14" width="%d" height="%d" as="geometry"/></mxCell>' % (
        escape("%s<br><font style=\"font-size:13px\" color=\"%s\">%s</font>" % (title, CB95, subtitle), {'"': "&quot;"}), EB15, EB50, WHITE, LEFT, W - 2 * LEFT, TITLE_H - 10))
    font = "fontFamily=Salesforce Sans;fontColor=%s;fontSize=11;fontStyle=1;" % EB15
    lane_index = 0
    order = sorted(shapes, key=lambda s: {"participant": 0, "lane": 1}.get(kind(s["id"]), 2))
    for s in order:
        k, i = kind(s["id"]), s["id"]
        g = '<mxGeometry x="%.1f" y="%.1f" width="%.1f" height="%.1f" as="geometry"/>' % (s["x"], s["y"], s["w"], s["h"])
        name = escape(names.get(i, ""), {'"': "&quot;"})
        if k == "participant":
            if elements[i].get("processRef") is None:
                st = "rounded=1;arcSize=8;whiteSpace=wrap;html=1;fillColor=%s;gradientColor=%s;strokeColor=%s;%sfontSize=14;" % (CB80, CB95, EB30, font)
            else:
                st = "swimlane;html=1;horizontal=0;startSize=30;rounded=1;arcSize=2;fillColor=%s;swimlaneFillColor=none;strokeColor=%s;fontColor=%s;fontFamily=Salesforce Sans;fontStyle=1;fontSize=13;shadow=1;" % (EB30, EB30, WHITE)
        elif k == "lane":
            fill = CB95 if lane_index % 2 == 0 else WHITE
            lane_index += 1
            st = "swimlane;html=1;horizontal=0;startSize=30;fillColor=%s;swimlaneFillColor=%s;strokeColor=%s;%sfontSize=12;" % (CB80, fill, CB80, font)
        elif k in ("userTask", "serviceTask"):
            hero = i in HERO_IDS
            marker = "user" if k == "userTask" else "service"
            colors = "fillColor=%s;strokeColor=%s;fontColor=%s;" % ((EB50, EB30, WHITE) if hero else (CB95, EB50, EB15))
            st = "shape=mxgraph.bpmn.task2;whiteSpace=wrap;rectStyle=rounded;size=12;html=1;taskMarker=%s;%sfontFamily=Salesforce Sans;fontSize=11;fontStyle=1;shadow=1;strokeWidth=1.5;" % (marker, colors)
        elif k == "startEvent":
            sym = "message" if elements[i].find(q("bpmn:messageEventDefinition")) is not None else "general"
            st = "shape=mxgraph.bpmn.event;html=1;verticalLabelPosition=bottom;labelBackgroundColor=none;verticalAlign=top;align=center;perimeter=ellipsePerimeter;outlineConnect=0;aspect=fixed;outline=standard;symbol=%s;fillColor=%s;strokeColor=%s;%s" % (sym, WHITE, EB50, font)
        elif k == "endEvent":
            sym = "message" if elements[i].find(q("bpmn:messageEventDefinition")) is not None else "terminate2" if False else "general"
            st = "shape=mxgraph.bpmn.event;html=1;verticalLabelPosition=bottom;labelBackgroundColor=none;verticalAlign=top;align=center;perimeter=ellipsePerimeter;outlineConnect=0;aspect=fixed;outline=end;symbol=%s;fillColor=%s;strokeColor=%s;%s" % (sym, WHITE, EB15, font)
        elif k == "exclusiveGateway":
            st = "shape=mxgraph.bpmn.gateway2;html=1;verticalLabelPosition=bottom;labelBackgroundColor=none;verticalAlign=top;align=center;perimeter=rhombusPerimeter;outlineConnect=0;outline=none;symbol=none;gwType=exclusive;fillColor=%s;strokeColor=%s;strokeWidth=2;%s" % (WHITE, EB50, font)
        elif k == "dataStoreReference":
            st = "shape=datastore;html=1;labelPosition=center;verticalLabelPosition=bottom;align=center;verticalAlign=top;fillColor=%s;strokeColor=%s;%s" % (CB95, EB30, font)
        elif k == "dataObjectReference":
            st = "shape=mxgraph.bpmn.data;html=1;labelPosition=center;verticalLabelPosition=bottom;align=center;verticalAlign=top;size=12;fillColor=%s;strokeColor=%s;%s" % (CB95, EB30, font)
        elif k == "textAnnotation":
            name = escape(texts.get(i, ""), {'"': "&quot;"})
            st = "shape=partialRectangle;html=1;top=0;right=0;bottom=0;fillColor=none;align=left;spacingLeft=6;whiteSpace=wrap;strokeColor=%s;strokeWidth=2.5;%s" % (TEAL, font)
        else:
            continue
        cells.append('<mxCell id="%s" value="%s" style="%s" vertex="1" parent="1">%s</mxCell>' % (i, name, st, g))
    for e in edges:
        k = kind(e["id"])
        el = elements[e["id"]]
        src = el.get("sourceRef")
        tgt = el.get("targetRef")
        if k in ("dataInputAssociation", "dataOutputAssociation"):
            parent = [p for p in elements.values() if el in list(p)]
            task = parent[0].get("id") if parent else None
            sref = el.find(q("bpmn:sourceRef"))
            tref = el.find(q("bpmn:targetRef"))
            src = sref.text if sref is not None else task
            tgt = tref.text if (tref is not None and k == "dataOutputAssociation") else task
        base = "html=1;rounded=1;%sfontSize=11;" % ("fontFamily=Salesforce Sans;fontColor=%s;fontStyle=1;" % EB30)
        if k == "sequenceFlow":
            st = base + "endArrow=block;endFill=1;strokeColor=%s;strokeWidth=2;" % EB15
        elif k == "messageFlow":
            st = base + "dashed=1;dashPattern=8 4;endArrow=open;endFill=0;startArrow=oval;startFill=0;strokeColor=%s;strokeWidth=1.5;" % EB30
        elif k == "association":
            st = base + "dashed=1;dashPattern=1 3;endArrow=none;strokeColor=%s;strokeWidth=1.5;" % TEAL
        else:
            st = base + "dashed=1;dashPattern=1 3;endArrow=open;endFill=0;strokeColor=%s;strokeWidth=1.5;" % EB30
        pts = "".join('<mxPoint x="%.1f" y="%.1f"/>' % p for p in e["pts"][1:-1])
        geo = '<mxGeometry relative="1" as="geometry"><mxPoint x="%.1f" y="%.1f" as="sourcePoint"/><mxPoint x="%.1f" y="%.1f" as="targetPoint"/>%s</mxGeometry>' % (
            e["pts"][0][0], e["pts"][0][1], e["pts"][-1][0], e["pts"][-1][1], ('<Array as="points">%s</Array>' % pts) if pts else "")
        name = escape(names.get(e["id"], ""), {'"': "&quot;"})
        cells.append('<mxCell id="%s" value="%s" style="%s" edge="1" parent="1" source="%s" target="%s">%s</mxCell>' % (e["id"], name, st, src, tgt, geo))
    xml = '<mxfile host="diagram-beautifier"><diagram name="%s" id="bpmn"><mxGraphModel grid="1" gridSize="10" guides="1" page="0"><root>%s</root></mxGraphModel></diagram></mxfile>' % (
        escape(title, {'"': "&quot;"}), "".join(cells))
    open(path, "w").write(xml)


if __name__ == "__main__":
    main()

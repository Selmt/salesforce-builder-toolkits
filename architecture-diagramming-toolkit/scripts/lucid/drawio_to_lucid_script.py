#!/usr/bin/env python3
"""Turn a .drawio page into a Lucid `lucid_run_script` source (one page per script).

Uses drawio_to_lucid.convert() for geometry, then emits compact data plus a builder that
adds the page and creates native blocks, BPMN shapes (with event/gateway types), pools and
lines, and styles text in batches. Font sizes: drawio px -> Lucid pt (x 0.45, measured on export).

  drawio_to_lucid_script.py OUT.js "PAGE TITLE" FILE.drawio
"""
import json
import re
import sys
from html.parser import HTMLParser

sys.path.insert(0, __import__("os").path.dirname(__file__))
from drawio_to_lucid import convert  # noqa: E402

PT = 0.45  # drawio px -> Lucid script pt (measured: 9pt renders ~20px)
END = {"arrow": "Arrow", "openArrow": "Open Arrow", "openCircle": "Centered Hollow Circle",
       "closedCircle": "CircleClosed", "hollowArrow": "Hollow Arrow", "none": "None"}
TRIG = {"none": "none", "message": "message", "timer": "timer", "signal": "signal",
        "error": "error", "terminate": "terminate", "conditional": "conditional"}


class _Runs(HTMLParser):
    """Lucid-subset HTML -> plain text, base style and styled runs."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text, self.runs, self.stack, self.base = "", [], [], {}

    def cur(self):
        st = {}
        for s in self.stack:
            st.update(s)
        return st

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "br":
            self.text += "\n"
            return
        css = {k.strip(): v.strip() for k, v in
               (p.split(":", 1) for p in (a.get("style") or "").split(";") if ":" in p)}
        st = {}
        if tag in ("b", "strong") or css.get("font-weight") == "bold":
            st["b"] = 1
        if tag in ("i", "em") or css.get("font-style") == "italic":
            st["i"] = 1
        if tag == "u":
            st["u"] = 1
        if "color" in css:
            st["c"] = css["color"]
        if "font-size" in css:
            st["fs"] = round(float(re.sub("[^0-9.]", "", css["font-size"])) * PT, 2)
        if tag == "p":
            self.base = dict(st, al=css.get("text-align", "center"))
            st = {}
        self.stack.append(st)

    def handle_endtag(self, tag):
        if tag != "br" and self.stack:
            self.stack.pop()

    def handle_data(self, data):
        start = len(self.text)
        self.text += data
        st = self.cur()
        if st and data.strip():
            self.runs.append((start, len(self.text), st))


def runs_of(h):
    if not h:
        return None
    p = _Runs()
    p.feed(h)
    p.close()
    text = p.text.strip("\n")
    lead = len(p.text) - len(p.text.lstrip("\n"))
    # drawio marks almost everything fontStyle=1, but the reference PNGs render regular weight and
    # bold Inter wraps (and clips) in the fixed-size BPMN tasks, so weight is dropped.
    base = {k: v for k, v in p.base.items() if k != "b"}
    spans = []
    for s, e, st in p.runs:
        diff = {k: v for k, v in st.items() if k != "b" and base.get(k) != v}
        if not diff:
            continue
        sub = p.text[s:e]
        s -= lead
        occ = text[:s].count(sub) + 1 if sub else 0
        if sub.strip() and occ:
            spans.append([sub, occ, diff])
    return {"t": text, "b": base, "sp": spans}


def _path_box(d):
    """Bounding box of an SVG path made of M/L/A commands."""
    xs, ys, lpts = [], [], []
    for cmd, args in re.findall(r"([MLA])([^MLAZ]*)", d):
        n = [float(v) for v in re.findall(r"-?\d+\.?\d*", args)]
        step = 7 if cmd == "A" else 2
        for k in range(0, len(n) - step + 1, step):
            xs.append(n[k + step - 2])
            ys.append(n[k + step - 1])
            if cmd == "L":
                lpts.append((xs[-1], ys[-1]))
    # folder tab: the first straight-segment shoulder below the top edge
    inner = [(x, y) for x, y in lpts if x > min(xs) + 1 and y > min(ys)]
    y1 = min([y for _, y in inner] or [min(ys)])
    tab = (min([x for x, y in inner if y == y1] or [min(xs)]) - min(xs), y1 - min(ys))
    return min(xs), min(ys), max(xs), max(ys), {round(v, 1) for v in xs + ys}, tab


def repair_geometry(path):
    """The beautifier wrote rounded SVG paths (packages, notes, frame tabs) to drawio as x,y = page
    origin and w,h = two of the path's coordinates. Rebuild those boxes from the sibling .svg and
    return the path of a fixed copy (or the original if nothing needed fixing)."""
    import os
    import tempfile
    import xml.etree.ElementTree as ET
    svg = path[:-len(".drawio")] + ".svg"
    tree = ET.parse(path)
    cells = [c for c in tree.getroot().iter("mxCell") if c.find("mxGeometry") is not None and not c.get("edge")]
    seen = {}
    for c in cells:
        g = c.find("mxGeometry")
        seen.setdefault((g.get("x"), g.get("y")), []).append(c)
    # The page origin is the top-most x,y shared by several cells (lifeline head/foot pairs also stack).
    stacked = [kv for kv in seen.items() if kv[0][0] and len(kv[1]) > 1]
    if not stacked or not os.path.exists(svg):
        return path
    origin = min(stacked, key=lambda kv: float(kv[0][1]))
    ox, oy = float(origin[0][0]), float(origin[0][1])
    paths = [(m.group(2).upper(), _path_box(m.group(1))) for m in
             re.finditer(r'<path d="([^"]*)"[^>]*?stroke:#([0-9A-Fa-f]{6})', open(svg).read())]
    for c in origin[1]:
        g = c.find("mxGeometry")
        w, h = round(float(g.get("width")), 1), round(float(g.get("height")), 1)
        stroke = (re.search(r"strokeColor=#([0-9A-Fa-f]{6})", c.get("style") or "") or [None, ""])[1].upper()
        hit = [b for col, b in paths if col == stroke and min(abs(w - v) for v in b[4]) < 0.11
               and min(abs(h - v) for v in b[4]) < 0.11]
        if hit:
            x0, y0, x1, y1, _, (tw, th) = hit[0]
            g.set("x", "%.1f" % (x0 + ox)), g.set("y", "%.1f" % (y0 + oy))
            g.set("width", "%.1f" % (x1 - x0)), g.set("height", "%.1f" % (y1 - y0))
            st = c.get("style") or ""
            if "shape=folder" in st:
                st = re.sub(r"tabWidth=[\d.]+", "tabWidth=%.0f" % tw, st)
                c.set("style", re.sub(r"tabHeight=[\d.]+", "tabHeight=%.0f" % th, st))
    out = os.path.join(tempfile.gettempdir(), "fixed-" + os.path.basename(path))
    tree.write(out, encoding="utf-8")
    return out


def page_data(path, title):
    page = convert(repair_geometry(path), "p", title)
    idx = {}
    B = []
    for s in page["shapes"]:
        bb = s["boundingBox"]
        st = s.get("style", {})
        fill = st.get("fill", {}).get("color")
        stroke = st.get("stroke", {})
        item = {"k": s["type"], "g": [bb["x"], bb["y"], bb["w"], bb["h"]]}
        if fill:
            item["f"] = fill
        if stroke:
            item["s"] = [stroke.get("color"), stroke.get("width", 1), stroke.get("style", "solid")]
        tx = runs_of(s.get("text"))
        if tx:
            item["x"] = tx
        if s["type"] == "bpmnEvent":
            item["e"] = [s["eventGroup"], TRIG.get(s["eventType"], "none")]
        if s["type"] == "bpmnGateway":
            item["e"] = s["gatewayType"]
        if s["type"] == "swimLanes":
            item["pool"] = {"title": runs_of("<p>%s</p>" % (s.get("_pool_title") or ""))["t"],
                            "fill": s.get("_pool_fill"), "fc": s.get("_pool_fc"),
                            "hdr": s["titleBar"]["height"],
                            "lanes": [[l["title"], l["width"], l["headerFill"], l["laneFill"]] for l in s["lanes"]]}
        # PlantUML hit areas (fill-opacity 0) arrive as solid black, unstroked rects: drop them.
        if (item["k"] == "rectangle" and not tx and (fill or "").upper() in ("#000000", "#000")
                and (not stroke or not stroke.get("width"))):
            continue
        # PlantUML data-store participants come through as small unlabelled boxes: draw them as cylinders.
        if (item["k"] == "rectangle" and not tx and item["g"][2:] == [36.0, 46.0]
                and (stroke.get("color") or "").upper() == "#022AC0"):
            item["k"] = "database"
        same = next((n for n, b in enumerate(B) if b == item and not tx), None)  # stacked duplicates
        idx[s["id"]] = len(B) if same is None else same
        if same is None:
            B.append(item)
    L = []
    for l in page["lines"]:
        e1, e2 = l["endpoint1"], l["endpoint2"]
        st = l["stroke"]
        item = {"st": [st["color"], st["width"], st["style"], END[e1["style"]], END[e2["style"]]],
                "sh": {"straight": "diagonal", "elbow": "elbow", "curved": "curve"}[l["lineType"]]}
        for key, e in (("a", e1), ("z", e2)):
            if e["type"] == "positionEndpoint":
                item[key] = [e["position"]["x"], e["position"]["y"]]
            else:
                item[key] = {"i": idx[e["shapeId"]]}
                if "position" in e:
                    item[key]["c"] = [e["position"]["x"], e["position"]["y"]]
        if l.get("text"):
            item["x"] = runs_of(l["text"][0]["text"])
        L.append(item)
    fit_below_labels(B)
    place_flow_labels(B, L)
    detach_close_labels(B, L)
    return {"title": title, "B": B, "L": L}


CH = 5.8  # px per character of 11px Inter, measured on export


def fit_below_labels(B):
    """Size the captions under events/gateways/data shapes to their text (drawio lets them overflow),
    keep them clear of lane headers, and push apart captions that collide on the same row."""
    heads = [(b["g"][0] + b["pool"]["hdr"], b["g"][0] + 2 * b["pool"]["hdr"]) for b in B if b["k"] == "swimLanes"]
    caps = []
    for n, b in enumerate(B):
        if b["k"] != "text" or b["g"][3] != 40 or b["x"]["b"].get("al") != "center" or n == 0:
            continue
        if B[n - 1]["k"] not in ("bpmnEvent", "bpmnGateway", "bpmnDataObject", "bpmnDataStore", "circle"):
            continue
        t = b["x"]["t"]
        longest = max(len(wd) for wd in t.split())
        w = round(max(B[n - 1]["g"][2] + 40, longest * CH + 16, min(len(t) * CH / 3 + 16, 170)))
        cx = b["g"][0] + b["g"][2] / 2
        x = cx - w / 2
        for h0, h1 in heads:
            if x < h1 + 4 and x + w > h0:
                x = h1 + 4
        # ...but never wider than the gap between the neighbouring shapes on the same rows
        y0, y1 = b["g"][1], b["g"][1] + b["g"][3]
        lo, hi = -1e9, 1e9
        for o in B:
            if o is b or o is B[n - 1] or o["k"] in ("swimLanes", "text"):
                continue
            ox, oy, ow, oh = o["g"]
            if oy < y1 and oy + oh > y0:
                if ox + ow <= cx:
                    lo = max(lo, ox + ow + 2)
                elif ox >= cx:
                    hi = min(hi, ox - 2)
        for h0, h1 in heads:
            if h1 < cx:
                lo = max(lo, h1 + 4)
        if x < lo or x + w > hi:
            # shift and trim into the free gap (off-centre if need be), keeping the longest word whole
            x0, x1 = max(x, lo), min(x + w, hi)
            if x1 - x0 < longest * CH + 8:
                x0, x1 = cx - (longest * CH + 8) / 2, cx + (longest * CH + 8) / 2
            x, w = x0, round(x1 - x0)
        b["g"][0], b["g"][2] = round(x, 1), w
        caps.append(b["g"])
    caps.sort(key=lambda g: g[0])
    for g1, g2 in zip(caps, caps[1:]):
        ov = g1[0] + g1[2] - g2[0]
        if ov > 0 and abs(g1[1] - g2[1]) < 20:
            g1[0] = round(g1[0] - ov / 2 - 2, 1)
            g2[0] = round(g2[0] + ov / 2 + 2, 1)


def _end_xy(B, e):
    if isinstance(e, list):
        return e
    x, y, w, h = B[e["i"]]["g"]
    rx, ry = e.get("c", [0.5, 0.5])
    return [x + rx * w, y + ry * h]


def place_flow_labels(B, L, w=170, h=22):
    """Lucid centres a line label on the line, so the label of a vertical message flow that enters
    a pool lands on the pool edge and is clipped by the header band. Put it in the gap between the
    pools instead: beside the line, the left one of a close pair right-aligned."""
    pools = [b["g"] for b in B if b["k"] == "swimLanes"]
    bands = [b["g"] for b in B if b["k"] == "rectangle" and b.get("x") and b["g"][2] > 1000]
    flows = []
    for n, l in enumerate(L):
        if not l.get("x") or l["st"][2] != "dashed":
            continue
        a, z = _end_xy(B, l["a"]), _end_xy(B, l["z"])
        if abs(a[0] - z[0]) > 10:
            continue
        top, bot = min(a[1], z[1]), max(a[1], z[1])
        for px, py, pw, ph in pools:
            for edge, gap in ((py, [g[1] + g[3] for g in bands if g[1] + g[3] <= py]),
                              (py + ph, [g[1] for g in bands if g[1] >= py + ph])):
                if top < edge < bot and gap:
                    near = min(gap, key=lambda v: abs(v - edge))
                    flows.append((a[0], (edge + near) / 2, n))
    flows.sort()
    for k, (lx, ly, n) in enumerate(flows):
        x = L[n].pop("x")
        left = k + 1 < len(flows) and flows[k + 1][0] - lx < w and abs(flows[k + 1][1] - ly) < h
        x["b"]["al"] = "right" if left else "left"
        B.append({"k": "text", "g": [round(lx - w - 6 if left else lx + 6, 1), round(ly - h / 2, 1), w, h], "x": x})


def detach_close_labels(B, L, near=70):
    """Lucid centres line labels; labels of near-parallel lines then overprint each other. Move such
    labels into text blocks beside their line (left one right-aligned, the others left-aligned)."""
    mids = []
    for n, l in enumerate(L):
        if l.get("x") and l["sh"] == "diagonal":
            a, z = _end_xy(B, l["a"]), _end_xy(B, l["z"])
            mids.append((n, (a[0] + z[0]) / 2, (a[1] + z[1]) / 2))
    hit = set()
    for i, (n1, x1, y1) in enumerate(mids):
        for n2, x2, y2 in mids[i + 1:]:
            if abs(x1 - x2) < near and abs(y1 - y2) < near / 2:
                hit |= {n1, n2}
    group = sorted((m for m in mids if m[0] in hit), key=lambda m: m[1])
    solid = [b["g"] for b in B if b["k"] not in ("swimLanes", "text")]
    w, h = 150, 30

    def free(r):
        return not any(r[0] < g[0] + g[2] and g[0] < r[0] + r[2] and r[1] < g[1] + g[3] and g[1] < r[1] + r[3]
                       for g in solid)

    for k, (n, _, _) in enumerate(group):
        x = L[n].pop("x")
        left = k == 0 or group[k][1] - group[k - 1][1] >= near
        x["b"]["al"] = "right" if left else "left"
        a, z = _end_xy(B, L[n]["a"]), _end_xy(B, L[n]["z"])
        for t in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8, 0.9, 0.1):
            px, py = a[0] + (z[0] - a[0]) * t, a[1] + (z[1] - a[1]) * t
            r = [round(px - w - 6 if left else px + 6, 1), round(py - h / 2, 1), w, h]
            if free(r):
                break
        B.append({"k": "text", "g": r, "x": x})


BUILDER = r"""
const C=skills.basecanvasediting, T=skills.text, P=skills.bpmn, S=skills.swimlanes;
const ES=(s)=>{try{C.editBlockStyle(s);}catch(e){}};
const CLR=async(id)=>{try{await C.setText({itemId:id,text:''});}catch(e){}};
const pageId = await skills.pages.addPage({title: D.title});
C.navigateToPage(pageId);
const ids=[], groups={}, aligns=[], spans=[];
const sty = (b)=>{const r=[]; if(b.fs) r.push({style:'fontSize',value:String(b.fs)});
  if(b.c) r.push({style:'textColor',value:b.c}); if(b.b) r.push({style:'bold',value:'true'});
  if(b.i) r.push({style:'italic',value:'true'}); if(b.u) r.push({style:'underline',value:'true'}); return r;};
const want = (id, x, isLine)=>{ if(!x) return; const k=JSON.stringify(sty(x.b)); (groups[k]=groups[k]||[]).push(id);
  if(!isLine && x.b.al && x.b.al!=='center') aligns.push([id,x.b.al]); for(const sp of x.sp) spans.push([id,sp]); };
const CLS={rectangle:'DefaultSquareBlock',text:'DefaultTextBlockNew',circle:'ShapeCircleBlock',database:'DatabaseBlock'};
for (const b of D.B) {
  const [x,y,w,h]=b.g, lab=b.x?b.x.t:'', place={location:{x,y},width:w,height:h,label:lab};
  let id;
  if (b.k==='swimLanes') {
    // BPMN pools don't render lane header colours or a vertical pool title, so nest two swimlanes:
    // outer one-lane = pool title band, inner = the lanes.
    const p=b.pool, hd=p.hdr;
    const o=S.create({orientation:'horizontal',laneTitles:[p.title||' '],location:{x,y},width:w,height:h,
      laneHeaderSize:hd,headerColor:p.fill,bodyColor:'#FFFFFF00',laneTitleVertical:true});
    S.resize(o.id,{width:w,height:h});
    await S.setHeaderTextStyle(o.id,{styles:[{style:'fontSize',value:'5.85'},{style:'textColor',value:p.fc}]});
    const n=S.create({orientation:'horizontal',laneTitles:p.lanes.map(l=>l[0]||' '),location:{x:x+hd,y},width:w-hd,height:h,
      laneSizes:p.lanes.map(l=>l[1]),laneHeaderSize:hd,headerColor:p.lanes[0][2],bodyColor:p.lanes[0][3],laneTitleVertical:true});
    S.resize(n.id,{width:w-hd});
    for (let k=0;k<3;k++){ const bb=S.read(n.id).boundingBox, d=(x+w)-(bb.x+bb.w); if(Math.abs(d)<0.5) break; S.resize(n.id,{width:bb.w+d}); }
    p.lanes.forEach((l,i)=>S.setStyle(n.id,{target:{index:i},headerColor:l[2],bodyColor:l[3]}));
    await S.setHeaderTextStyle(n.id,{styles:[{style:'fontSize',value:'5.4'},{style:'textColor',value:'#001E5B'}]});
    ES({itemId:o.id,lineColor:p.fill}); ES({itemId:n.id,lineColor:p.fill});
    ids.push(n.id); continue;
  }
  if (b.k==='bpmnActivity') id=P.createTask(place);
  else if (b.k==='bpmnEvent') { id=P.createEvent({...place,label:'x',group:b.e[0],trigger:b.e[1]}); await CLR(id); }
  else if (b.k==='bpmnGateway') { id=P.createGateway({...place,label:'x',type:b.e}); await CLR(id); }
  else if (b.k==='bpmnDataObject') { id=P.createDataObject({...place,label:'x'}); await CLR(id); }
  else if (b.k==='bpmnDataStore') { id=P.createDataStore({...place,label:'x'}); await CLR(id); }
  else if (b.k==='bpmnTextAnnotation') id=P.createTextAnnotation({...place,label:lab||'x'});
  else { const r=await C.createBlock({className:CLS[b.k]||'DefaultSquareBlock',x,y,width:w,height:h,label:lab}); id=r.id; }
  const es={itemId:id};
  if (b.f) es.fillColor=b.f;
  if (b.s) { es.lineColor=b.s[0]; es.lineWidth=b.s[1]; es.strokeStyle=b.s[2]; }
  else if (b.k==='text') { es.fillColor='#FFFFFF00'; es.lineColor='#FFFFFF00'; es.lineWidth=0; }
  if (Object.keys(es).length>1) ES(es);
  want(id,b.x,false); ids.push(id);
}
const lids=[];
const ep=(e,style)=> Array.isArray(e) ? {kind:'position',x:e[0],y:e[1],style}
  : (e.c ? {kind:'block',blockId:ids[e.i],connection:{x:e.c[0],y:e.c[1]},style} : {kind:'block',blockId:ids[e.i],style});
for (const l of D.L) {
  const [col,w,ds,s1,s2]=l.st;
  const r=C.createLine({from:ep(l.a,s1),to:ep(l.z,s2),shape:l.sh,label:l.x?l.x.t:undefined,
    style:{lineColor:col,lineWidth:w,strokeStyle:ds,endpoint1:s1,endpoint2:s2}});
  lids.push(r.lineId); if(l.x) want(r.lineId,l.x,true);
}
const errs=[];
for (const k in groups) { const st=JSON.parse(k); if(st.length) await T.setItemsTextStyle({itemIds:groups[k],styles:st}).catch(e=>errs.push('g:'+e.message)); }
for (const [id,al] of aligns) await T.setTextAlignment({itemId:id,textAlign:al}).catch(e=>errs.push('a:'+e.message));
for (const [id,sp] of spans) await T.setPartialTextStyle({itemId:id,textAreaName:'Text',substring:sp[0],occurrences:[sp[1]],styles:sty(sp[2])}).catch(e=>errs.push('p:'+e.message));
// Blocks grow to fit their label at the default font before it is shrunk; put the geometry back.
const want_g={}; D.B.forEach((b,i)=>{ if(b.k!=='swimLanes') want_g[ids[i]]=b.g; });
const now=JSON.parse(JSON.stringify(await C.inspect(Object.keys(want_g))));
let regrown=0;
for (const it of now) { const g=want_g[it.id], bb=it.boundingBox; if(!g||!bb) continue;
  if (Math.abs(bb.h-g[3])>0.5||Math.abs(bb.w-g[2])>0.5||Math.abs(bb.y-g[1])>0.5) {
    await C.resizeBlock({itemId:it.id,width:g[2],height:g[3]}); await C.moveBlock({itemId:it.id,x:g[0],y:g[1]}); regrown++; } }
let overflow=[];
try { const v=await C.validateCanvas({validators:['textOverflow']});
  overflow=JSON.parse(JSON.stringify(v.issues||[])).slice(0,8).map(i=>i.message||i); } catch(e){ overflow=['validate:'+e.message]; }
return {pageId, blocks:ids.length, lines:lids.length, errs:errs.slice(0,8), nerr:errs.length, regrown, overflow};
"""


def main():
    out, title, path = sys.argv[1:4]
    data = page_data(path, title)
    dj = re.sub(r"(?<=\d)\.0(?=[,\]}])", "", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    js = "const D=" + dj + ";\n" + BUILDER
    open(out, "w").write(js)
    print(title, "blocks", len(data["B"]), "lines", len(data["L"]), "bytes", len(js.encode()))


if __name__ == "__main__":
    main()

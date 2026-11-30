// 01 — Solution architecture (the hub view). Paste into one `use_figma` call (load the figma-use skill
// first; pass skillNames "figma-use"). Replace SPEC only. Output: one absolutely positioned frame with
// nested boundaries, SLDS icon cards and routed, labelled connectors. Returns the frame id: keep it
// for 04-link-views.js.
//
// Layout tips: plan on a grid (cards 240–600 wide, 95–150 high, 30–40 px gaps). Leave 20–40 px
// corridors between boundaries; connectors route through them. Number labels in request order.
// Check the screenshot: no connector may cross a card; move cards or add `via` points until clean.

const SPEC = {
  name: 'A — Solution architecture',
  x: 0, y: 0, width: 2600, height: 1520,
  kicker: '<PRODUCT>  •  Solution architecture  •  <PHASE / as deployed>  •  <DATE>',
  title: '<One sentence: how the solution runs, from who/what triggers it to the result>',
  subtitle: '<Audience>  |  Numbered arrows follow one request. Inside the blue boundary is live; nothing outside it is connected.',
  legend: 'Legend:  green border = build  •  blue = Salesforce platform  •  grey = data  •  amber = controls  •  dashed = not connected  •  numbers = order of one request',
  // style: org (solid blue, no fill) | platform (blue tint) | build (green tint) | data (grey tint) | external (dashed grey)
  boundaries: [
    { x: 360, y: 190, w: 1700, h: 1210, title: 'SALESFORCE ORG  •  <clouds>', style: 'org' },
    { x: 390, y: 240, w: 1640, h: 190, title: 'EXPERIENCE', style: 'platform' },
    { x: 390, y: 470, w: 1010, h: 430, title: 'APEX + AUTOMATION  (build)', style: 'build' },
    { x: 1430, y: 470, w: 600, h: 430, title: 'EINSTEIN GENERATIVE AI', style: 'platform' },
    { x: 390, y: 940, w: 1010, h: 430, title: 'SALESFORCE DATA', style: 'data' },
    { x: 1430, y: 940, w: 600, h: 430, title: 'DATA 360', style: 'data' },
    { x: 2120, y: 470, w: 440, h: 900, title: 'POTENTIAL INTEGRATIONS  •  NOT CONNECTED', style: 'external' },
  ],
  // kind: build | platform | control | data | off.  icon: key from ICON below, or null.
  cards: [
    { id: 'user', x: 60, y: 300, w: 240, h: 110, icon: 'user', name: 'Service agent', type: 'Person', desc: 'Owns every decision', kind: 'platform' },
    { id: 'ui', x: 420, y: 280, w: 480, h: 120, icon: 'lwc', name: '<UI components>', type: 'LWC', desc: '<what they do>' },
    { id: 'svc', x: 760, y: 520, w: 610, h: 140, icon: 'apex', name: '<Services>', type: 'Apex', desc: '<class names>' },
    { id: 'tpl', x: 1460, y: 520, w: 540, h: 110, icon: 'promptBuilder', name: 'Prompt templates', type: 'Prompt Builder', desc: '<count, naming>', kind: 'platform' },
    { id: 'trust', x: 1460, y: 660, w: 540, h: 100, icon: 'bot', name: 'Einstein Trust Layer', type: 'Salesforce platform', desc: '', kind: 'platform' },
    { id: 'llm', x: 1460, y: 785, w: 540, h: 95, icon: 'model', name: 'LLM', type: '<model>', desc: '', kind: 'platform' },
    { id: 'case', x: 420, y: 990, w: 300, h: 130, icon: 'case', name: 'Case', type: 'Service Cloud', desc: '', kind: 'data' },
    { id: 'idx', x: 1460, y: 990, w: 260, h: 140, icon: 'search', name: 'Search index', type: '<Index__dlm>', desc: '', kind: 'data' },
    { id: 'ext1', x: 2150, y: 520, w: 380, h: 96, icon: null, name: '<External system>', type: 'Potential', desc: '<what it would add>', kind: 'off' },
  ],
  // from/to: card ids. fromSide/toSide: top|bottom|left|right. fromOffset/toOffset: px along the side
  // from its centre. via: optional extra corner points [[x,y],...]. label + optional lx/ly position.
  connectors: [
    { from: 'user', fromSide: 'right', to: 'ui', toSide: 'left', label: '1  works the case' },
    { from: 'ui', fromSide: 'bottom', to: 'svc', toSide: 'top', fromOffset: 140, toOffset: -165, label: '2  @AuraEnabled [Apex]' },
    { from: 'svc', fromSide: 'right', to: 'tpl', toSide: 'left', fromOffset: -10, toOffset: 5, label: '3  Connect API' },
    { from: 'tpl', fromSide: 'bottom', to: 'trust', toSide: 'top' },
    { from: 'trust', fromSide: 'bottom', to: 'llm', toSide: 'top', label: '4  protected call' },
    { from: 'svc', fromSide: 'bottom', to: 'idx', toSide: 'top', fromOffset: 140, via: [[1590, 915]], label: '3  hybrid search' },
  ],
  notes: [{ x: 2150, y: 1200, text: 'Would plug into <extension point>.\nNo callouts today.' }],
};

// SLDS Foundation - Icons (Standard Icons). Find more with search_design_system,
// includeLibraryKeys [SLDS Foundation - Icons], query "Standard Icons <thing>".
const ICON = {
  agent: '91679b841510ba8ad8a9223cf4b2baf73d8d8216', apex: '75683819a306f6ce196c70bc9ca7d4cd98661eca',
  plugin: '6edddcd0f4335b8e57099b41978495b64f3c441d', flow: '0fa83ea35218a6805190cd643a2f340dbeec672f',
  lwc: '58b912411d3c3581d6f60a202f360ef4ab7d7c6d', workspace: '1e939fa19e2c1184e89480d53cf93336a1bb50b7',
  case: '0d266dc06c877f7ea8bf44d5f7cc74d78030d427', email: 'e554676bf04460584d36d3745c8f25ef6fd4fd84',
  knowledge: '8208fc39c0a1ea95caec3000be1b7a0e54b692b0', workOrder: 'b76b0136456aa32e575df743096c4d78428ca34e',
  search: '3b8af88ab86cafdfe19ef63e0869575f237110af', user: 'ddda362a402ec0d2a0b2222d9cafb125b5defa5f',
  customer: 'f8b6641c750cef30bcb249b331d359be71c2296d', customObject: '9fe63b5a185a9756eb17908d3e5086a9953412ad',
  bot: 'e3108c01b117f543801b29b3132a86e887c582d4', dataCloud: '386ac599d43a4130b1bc5a1e983645b17b578576',
  promptBuilder: '61e2f32b29dcef25af610ce8d4b7b7c750b0c8b5', model: '29f7fd65163d7005012b5aafa7786d7bc6a0ae3e',
  verify: '73a29f31c14c79b7e30c4bdebe3c4e37e7ed14e6', metadata: 'e26e09dd5b9f16e60f22eabf52c8b6e9d3b8a90d',
};

// ---------- builder (no edits needed below) ----------
const V = { blue50: '33dd42199d0fd08dcc46f7e590b6f351eb1ed29a', blue95: 'b81a2f9456ded76a262eb799e71f7abccae64fda', blue20: '861c335b26a0f9d644a157a38cd958e3994f41bf', green50: 'a282000dbf9bb87953692f4891b9991fb5311190', green95: '62fea2e066d2d9470c5010fcde5fec35c840ff3e', orange50: '0cedd5a76a8ea0c1f99cf0f4b4d0aa23a6f2f9dd', orange95: '0aa4b302143403d29e188983d14f9f1f8f702a31', n100: 'd7cc18579fd6fdd7b6d53333244beb8d88e21ccf', n95: '18e687777d9ec8f5fa171db0722ad61d14c8509e', n80: '0756c27d73cd4d819259d3645ef4d4e7ae43d42b', n40: '7677d6ef4c275a63d2a94c565cfdfcc8c87613c0', n10: '8aed9c9bbd7e5d662ee8e83823504f4a5af5fbed' };
const C = Object.fromEntries(Object.entries(V).map(([k, v]) => [k, $fig.getVar(v)]));
const p = (v) => [{ type: 'SOLID', color: v }];
const t = (s, z, w, c, o = {}) => $fig.text({ characters: s, fontName: { family: 'Salesforce Sans', style: w }, fontSize: z, fills: p(c), ...o });
const nodes = [], wires = [], pills = [];
const BST = { org: [null, C.blue50, false], platform: [C.blue95, C.blue50, true], build: [C.green95, C.green50, true], data: [C.n95, C.n40, true], external: [null, C.n80, true] };
for (const b of SPEC.boundaries) {
  const [fill, stroke, dashed] = BST[b.style || 'data'];
  nodes.push($fig.rectangle({ x: b.x, y: b.y, width: b.w, height: b.h, fills: fill ? p(fill) : [], strokes: p(stroke), strokeWeight: 1.5, ...(dashed ? { dashPattern: [8, 6] } : {}), cornerRadius: 18 }));
  nodes.push(t(b.title, 13, 'Bold', stroke, { x: b.x + 18, y: b.y + 12 }));
}
const KS = { build: [C.n100, C.green50, C.green50], platform: [C.n100, C.blue50, C.blue50], control: [C.orange95, C.orange50, C.orange50], data: [C.n100, C.n40, C.n40], off: [C.n100, C.n80, C.n40] };
const byId = {};
for (const c of SPEC.cards) {
  byId[c.id] = c;
  const [bg, st, tc] = KS[c.kind || 'build'], off = c.kind === 'off';
  nodes.push($fig.autoLayout({ name: 'card: ' + c.id, x: c.x, y: c.y, width: c.w, height: c.h, layoutMode: 'HORIZONTAL', itemSpacing: 12, paddingTop: 14, paddingRight: 14, paddingBottom: 14, paddingLeft: 14, fills: p(bg), strokes: p(st), strokeWeight: off ? 1 : 1.5, ...(off ? { dashPattern: [6, 4] } : {}), cornerRadius: 12,
    effects: off ? [] : [{ type: 'DROP_SHADOW', color: { r: 0.01, g: 0.18, b: 0.38, a: 0.1 }, offset: { x: 0, y: 2 }, radius: 6, spread: 0, visible: true, blendMode: 'NORMAL' }] }, [
    ...(c.icon && ICON[c.icon] ? [$fig.instance(ICON[c.icon], { width: 40, height: 40 })] : []),
    $fig.autoLayout({ layoutMode: 'VERTICAL', layoutSizingHorizontal: 'FILL', itemSpacing: 3 }, [
      t(c.name, 15, 'Bold', off ? C.n40 : C.n10, { layoutSizingHorizontal: 'FILL' }),
      t(c.type, 11, 'Bold', tc, { layoutSizingHorizontal: 'FILL' }),
      ...(c.desc ? [t(c.desc, 12, 'Regular', C.n40, { layoutSizingHorizontal: 'FILL' })] : [])])]));
}
const anchor = (c, side, off = 0) => side === 'top' ? [c.x + c.w / 2 + off, c.y] : side === 'bottom' ? [c.x + c.w / 2 + off, c.y + c.h]
  : side === 'left' ? [c.x, c.y + c.h / 2 + off] : [c.x + c.w, c.y + c.h / 2 + off];
// Orthogonal by construction: any two consecutive points that are not axis-aligned get a corner,
// leaving the start side in its natural direction (vertical from top/bottom, horizontal from left/right).
const orthogonal = (pts, startVertical) => {
  const out = [pts[0]]; let vertical = startVertical;
  for (let i = 1; i < pts.length; i++) {
    const a = out[out.length - 1], b = pts[i];
    if (a[0] !== b[0] && a[1] !== b[1]) { out.push(vertical ? [a[0], b[1]] : [b[0], a[1]]); vertical = !vertical; }
    out.push(b); vertical = !(b[0] === out[out.length - 2][0]) ? false : true;
  }
  return out;
};
const route = (s, e, fs, ts, via) => {
  const vert = (x) => x === 'top' || x === 'bottom';
  if (via && via.length) return orthogonal([s, ...via, e], vert(fs));
  if (s[0] === e[0] || s[1] === e[1]) return [s, e];
  if (vert(fs) && vert(ts)) { const my = (s[1] + e[1]) / 2; return [s, [s[0], my], [e[0], my], e]; }
  if (!vert(fs) && !vert(ts)) { const mx = (s[0] + e[0]) / 2; return [s, [mx, s[1]], [mx, e[1]], e]; }
  return vert(fs) ? [s, [s[0], e[1]], e] : [s, [e[0], s[1]], e];
};
for (const k of SPEC.connectors) {
  const a = byId[k.from], b = byId[k.to];
  if (!a || !b) throw new Error('connector references unknown card: ' + k.from + ' -> ' + k.to);
  const pts = route(anchor(a, k.fromSide, k.fromOffset), anchor(b, k.toSide, k.toOffset), k.fromSide, k.toSide, k.via);
  const xs = pts.map((q) => q[0]), ys = pts.map((q) => q[1]);
  const minX = Math.min(...xs) - 8, minY = Math.min(...ys) - 8, w = Math.max(...xs) + 8 - minX, h = Math.max(...ys) + 8 - minY;
  const r = pts.map(([x, y]) => [x - minX, y - minY]);
  const [x1, y1] = r[r.length - 2], [x2, y2] = r[r.length - 1], ang = Math.atan2(y2 - y1, x2 - x1);
  const bx = x2 - 11 * Math.cos(ang), by = y2 - 11 * Math.sin(ang);
  const pa = [bx + 6 * Math.sin(ang), by - 6 * Math.cos(ang)], pb = [bx - 6 * Math.sin(ang), by + 6 * Math.cos(ang)];
  wires.push($fig.svg(`<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M ${r.map((q) => q.join(' ')).join(' L ')}" stroke="#014486" stroke-width="2" ${k.dashed ? 'stroke-dasharray="6 5"' : ''} stroke-linejoin="round"/><path d="M ${x2} ${y2} L ${pa[0]} ${pa[1]} L ${pb[0]} ${pb[1]} Z" fill="#014486"/></svg>`, { name: 'connector: ' + k.from + ' -> ' + k.to, x: minX, y: minY }));
  if (k.label) {
    let lx = k.lx, ly = k.ly;
    if (lx == null) {   // centre of the longest segment, nudged off the line
      let best = 0, bi = 0;
      for (let i = 0; i < pts.length - 1; i++) { const d = Math.abs(pts[i + 1][0] - pts[i][0]) + Math.abs(pts[i + 1][1] - pts[i][1]); if (d > best) { best = d; bi = i; } }
      const [p1, p2] = [pts[bi], pts[bi + 1]];
      const horiz = p1[1] === p2[1];
      lx = (p1[0] + p2[0]) / 2 + (horiz ? -60 : 10); ly = (p1[1] + p2[1]) / 2 + (horiz ? -28 : -10);
    }
    pills.push($fig.autoLayout({ name: 'label: ' + k.label, x: lx, y: ly, layoutMode: 'HORIZONTAL', paddingTop: 4, paddingBottom: 4, paddingLeft: 8, paddingRight: 8, cornerRadius: 999, fills: p(C.n100), strokes: p(C.n80), strokeWeight: 1 }, [t(k.label, 11, 'Bold', C.blue20)]));
  }
}
for (const n of SPEC.notes || []) nodes.push(t(n.text, 12, 'Regular', C.n40, { x: n.x, y: n.y }));
const head = [t(SPEC.kicker, 16, 'Bold', C.blue50, { x: 60, y: 40 }), t(SPEC.title, 30, 'Bold', C.n10, { x: 60, y: 66 }), t(SPEC.subtitle, 16, 'Regular', C.n40, { x: 60, y: 110 }), t(SPEC.legend, 13, 'Regular', C.n40, { x: 60, y: SPEC.height - 80 })];
const frame = $fig.frame({ name: SPEC.name, x: SPEC.x, y: SPEC.y, width: SPEC.width, height: SPEC.height, fills: p(C.n100), strokes: p(C.n80), strokeWeight: 1, cornerRadius: 20, clipsContent: true }, [...head, ...nodes, ...wires, ...pills]);
frame.screenshot({ scale: 0.5 });

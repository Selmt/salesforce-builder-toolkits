// Figma architecture kit for the Figma MCP `use_figma` tool (Plugin API + $fig builder).
// For a full project set, prefer the tested, spec-driven builders in templates/figma/ (01 hub,
// 02 prompt templates, 03 use-case chains, 04 links) and RUNBOOK-figma-architecture-set.md.
// This file keeps the shared helpers for other views (columns, frames, callouts).
// Paste the KIT block at the top of each use_figma script, then call one builder per frame.
// Load the figma-use skill before any use_figma call. One frame per call; at most 5 screenshots.
//
// Colours are SLDS Foundation - Color library variables (Salesforce org library), bound as
// variables rather than hex so the file stays on the design system. Keys verified Oct 2026.
// If search_design_system returns different keys in your org, replace them here.

// ---------- KIT ----------
const V = {
  blue50: '33dd42199d0fd08dcc46f7e590b6f351eb1ed29a', blue95: 'b81a2f9456ded76a262eb799e71f7abccae64fda',
  blue20: '861c335b26a0f9d644a157a38cd958e3994f41bf',
  green50: 'a282000dbf9bb87953692f4891b9991fb5311190', green95: '62fea2e066d2d9470c5010fcde5fec35c840ff3e',
  orange50: '0cedd5a76a8ea0c1f99cf0f4b4d0aa23a6f2f9dd', orange95: '0aa4b302143403d29e188983d14f9f1f8f702a31',
  n100: 'd7cc18579fd6fdd7b6d53333244beb8d88e21ccf', n95: '18e687777d9ec8f5fa171db0722ad61d14c8509e',
  n80: '0756c27d73cd4d819259d3645ef4d4e7ae43d42b', n40: '7677d6ef4c275a63d2a94c565cfdfcc8c87613c0',
  n10: '8aed9c9bbd7e5d662ee8e83823504f4a5af5fbed',
};
const C = Object.fromEntries(Object.entries(V).map(([k, key]) => [k, $fig.getVar(key)]));
const p = (v) => [{ type: 'SOLID', color: v }];
const t = (s, z = 13, w = 'Regular', c = C.n10, o = {}) =>
  $fig.text({ characters: s, fontName: { family: 'Salesforce Sans', style: w }, fontSize: z, fills: p(c), ...o });
// Meaning of colour, used in every legend: build = what the project built, platform = Salesforce,
// control = human or deterministic control, data = data / index, off = built but switched off or existing.
const KIND = {
  build: [C.green95, C.green50, C.green50], platform: [C.blue95, C.blue50, C.blue20],
  control: [C.orange95, C.orange50, C.orange50], data: [C.n95, C.n40, C.n10], off: [C.n100, C.n80, C.n40],
};
// Component box: name, [type: technology], purpose. Dashed border = off / existing.
const comp = ([name, type, purpose, kind = 'build']) => {
  const [bg, st, fg] = KIND[kind];
  return $fig.autoLayout({ layoutMode: 'VERTICAL', layoutSizingHorizontal: 'FILL', itemSpacing: 3,
    paddingTop: 9, paddingRight: 10, paddingBottom: 9, paddingLeft: 10, fills: p(bg), strokes: p(st), strokeWeight: 1,
    ...(kind === 'off' ? { dashPattern: [5, 4] } : {}), cornerRadius: 8 },
    [t(name, 13, 'Bold', fg, { layoutSizingHorizontal: 'FILL' }), t(`[${type}]`, 10, 'Bold', C.n40, { layoutSizingHorizontal: 'FILL' }),
     ...(purpose ? [t(purpose, 11, 'Regular', C.n40, { layoutSizingHorizontal: 'FILL' })] : [])]);
};
const column = (title, items) => $fig.autoLayout({ layoutMode: 'VERTICAL', layoutSizingHorizontal: 'FILL',
  layoutSizingVertical: 'FILL', itemSpacing: 7, paddingTop: 11, paddingRight: 9, paddingBottom: 11, paddingLeft: 9,
  fills: p(C.n100), strokes: p(C.n80), strokeWeight: 1, cornerRadius: 12 },
  [t(title, 11, 'Bold', C.blue20, { layoutSizingHorizontal: 'FILL' }), ...items.map(comp)]);
// Arrow between columns: verb + [protocol]. Keep labels to 2-3 short lines.
const arrow = (label) => $fig.autoLayout({ layoutMode: 'VERTICAL', width: 52, layoutSizingVertical: 'FILL',
  primaryAxisAlignItems: 'CENTER', counterAxisAlignItems: 'CENTER', itemSpacing: 3 },
  [t('\u2192', 22, 'Bold', C.blue50), t(label, 9, 'Regular', C.n40, { textAlignHorizontal: 'CENTER', width: 52 })]);
// 1600x900 frame: header (product, notation, date; title; audience | question), body, footer legend.
const frame = ({ name, x, y, product, notation, date, title, audience, question, body, footerLeft, legend }) => {
  const hdr = $fig.autoLayout({ layoutMode: 'VERTICAL', layoutSizingHorizontal: 'FILL', itemSpacing: 8, paddingBottom: 14 }, [
    $fig.autoLayout({ layoutMode: 'HORIZONTAL', layoutSizingHorizontal: 'FILL', primaryAxisAlignItems: 'SPACE_BETWEEN' },
      [t(product, 18, 'Bold', C.blue50), t(`${notation}  \u2022  ${date}`, 16, 'Regular', C.n40)]),
    t(title, 34, 'Bold', C.n10, { layoutSizingHorizontal: 'FILL' }),
    t(`${audience}  |  ${question}`, 17, 'Regular', C.n40, { layoutSizingHorizontal: 'FILL' })]);
  const ftr = $fig.autoLayout({ layoutMode: 'HORIZONTAL', layoutSizingHorizontal: 'FILL', primaryAxisAlignItems: 'SPACE_BETWEEN', paddingTop: 12 },
    [t(footerLeft, 13, 'Bold', C.blue50), t(legend, 13, 'Regular', C.n40)]);
  return $fig.autoLayout({ name, x, y, width: 1600, height: 900, layoutMode: 'VERTICAL', paddingTop: 34, paddingRight: 44,
    paddingBottom: 26, paddingLeft: 44, fills: p(C.n100), strokes: p(C.n80), strokeWeight: 1, cornerRadius: 20, clipsContent: true },
    [hdr, body, ftr]);
};
const bodyPanel = (children, layoutMode = 'VERTICAL') => $fig.autoLayout({ layoutMode, layoutSizingHorizontal: 'FILL',
  layoutSizingVertical: 'FILL', itemSpacing: 10, paddingTop: 14, paddingRight: 14, paddingBottom: 14, paddingLeft: 14,
  fills: p(C.blue95), cornerRadius: 16 }, children);
const callout = (label, text, kind = 'control') => $fig.autoLayout({ layoutMode: 'HORIZONTAL', layoutSizingHorizontal: 'FILL',
  itemSpacing: 10, paddingTop: 10, paddingBottom: 10, paddingLeft: 14, paddingRight: 14, fills: p(KIND[kind][0]),
  strokes: p(C.n80), strokeWeight: 1, cornerRadius: 10 },
  [t(label, 14, 'Bold', KIND[kind][1]), t(text, 13, 'Regular', C.n40, { layoutSizingHorizontal: 'FILL' })]);
// ---------- END KIT ----------

// Example: one per-use-case component view (C4 Level 3), left to right = one request.
// cols: arrays of [name, type, purpose, kind]; every name must exist in the code (see sf-extract-wiring.sh).
const chainView = ({ name, x, y, product, title, question, cols, writeClass, writeNote }) => {
  const HEAD = ['1  UI', '2  APEX', '3  INPUTS + PROVIDERS', '4  PROMPT TEMPLATE', '5  GROUNDING DATA', '6  MODEL + GUARD', '7  WRITES + AUDIT'];
  const ARROWS = ['Apex /\nInvocable', 'builds\ninputs', 'prompt\ninputs', 'retrieval', 'Connect\nAPI', 'JSON\nresult'];
  const row = [];
  cols.forEach((items, i) => { row.push(column(HEAD[i], items)); if (i < cols.length - 1) row.push(arrow(ARROWS[i])); });
  const body = bodyPanel([
    $fig.autoLayout({ layoutMode: 'HORIZONTAL', layoutSizingHorizontal: 'FILL', layoutSizingVertical: 'FILL', itemSpacing: 2 }, row),
    callout(writeClass, writeNote, writeClass === 'W0' ? 'off' : 'control')]);
  return frame({ name, x, y, product, notation: 'C4 Level 3 component', date: '<DATE>', title, audience: 'Developers',
    question, body, footerLeft: 'LEFT TO RIGHT = ONE REQUEST',
    legend: 'Green = build  \u2022  Blue = platform  \u2022  Amber = control  \u2022  Grey = data  \u2022  Dashed = off / existing' });
};
// chainView({...}).screenshot({ scale: 0.5 });

// ---------- REAL ARCHITECTURE DIAGRAM: boundaries + icons + routed connectors ----------
// Cards in auto-layout columns with "→" glyphs between them are NOT an architecture diagram
// (GOTCHAS #0). For the headline solution view use an absolutely positioned frame (~2600x1520):
// nested boundaries (org > platform areas), SLDS standard icons on every component, and real
// orthogonal connectors drawn as SVG paths with an arrowhead and a verb [protocol] pill, numbered
// in request order. Plan coordinates on a grid first; route connectors through the gaps between
// boundaries so no line crosses a card. Keep potential systems outside the org boundary, dashed.
//
// SLDS Foundation - Icons (Standard Icons), component keys verified Oct 2026:
const ICON = {
  agent: '91679b841510ba8ad8a9223cf4b2baf73d8d8216',      // agent_astro (Agentforce)
  apex: '75683819a306f6ce196c70bc9ca7d4cd98661eca', plugin: '6edddcd0f4335b8e57099b41978495b64f3c441d',
  flow: '0fa83ea35218a6805190cd643a2f340dbeec672f', lwc: '58b912411d3c3581d6f60a202f360ef4ab7d7c6d',
  workspace: '1e939fa19e2c1184e89480d53cf93336a1bb50b7', case: '0d266dc06c877f7ea8bf44d5f7cc74d78030d427',
  email: 'e554676bf04460584d36d3745c8f25ef6fd4fd84', knowledge: '8208fc39c0a1ea95caec3000be1b7a0e54b692b0',
  workOrder: 'b76b0136456aa32e575df743096c4d78428ca34e', search: '3b8af88ab86cafdfe19ef63e0869575f237110af',
  user: 'ddda362a402ec0d2a0b2222d9cafb125b5defa5f', customer: 'f8b6641c750cef30bcb249b331d359be71c2296d',
  customObject: '9fe63b5a185a9756eb17908d3e5086a9953412ad', bot: 'e3108c01b117f543801b29b3132a86e887c582d4',
  dataCloud: '386ac599d43a4130b1bc5a1e983645b17b578576', promptBuilder: '61e2f32b29dcef25af610ce8d4b7b7c750b0c8b5',
  model: '29f7fd65163d7005012b5aafa7786d7bc6a0ae3e', verify: '73a29f31c14c79b7e30c4bdebe3c4e37e7ed14e6',
  metadata: 'e26e09dd5b9f16e60f22eabf52c8b6e9d3b8a90d',
};
// Find more: search_design_system with includeLibraryKeys = SLDS Foundation - Icons
// (lk-c09389289e65ec197f3bd67aa05853d8582457272e2a57dfcec6727a162c7b50cc7fb7640ff7cfb4e527bdff6f0bf7ce22e0922836ceef92b5363b57db739c06)
// and queries like "Standard Icons <thing>".
const nodes = [], wires = [], pills = [];
const boundary = (x, y, w, h, title, fill, stroke, dashed = true) => {
  nodes.push($fig.rectangle({ x, y, width: w, height: h, fills: fill ? p(fill) : [], strokes: p(stroke), strokeWeight: 1.5,
    ...(dashed ? { dashPattern: [8, 6] } : {}), cornerRadius: 18 }));
  nodes.push(t(title, 13, 'Bold', stroke, { x: x + 18, y: y + 12 }));
};
const iconCard = (x, y, w, h, icon, name, type, desc, border = C.green50, dashed = false) =>
  nodes.push($fig.autoLayout({ x, y, width: w, height: h, layoutMode: 'HORIZONTAL', itemSpacing: 12, paddingTop: 14,
    paddingRight: 14, paddingBottom: 14, paddingLeft: 14, fills: p(C.n100), strokes: p(border), strokeWeight: 1.5,
    ...(dashed ? { dashPattern: [6, 4] } : {}), cornerRadius: 12 }, [
    ...(icon ? [$fig.instance(icon, { width: 40, height: 40 })] : []),
    $fig.autoLayout({ layoutMode: 'VERTICAL', layoutSizingHorizontal: 'FILL', itemSpacing: 3 }, [
      t(name, 15, 'Bold', C.n10, { layoutSizingHorizontal: 'FILL' }), t(type, 11, 'Bold', border, { layoutSizingHorizontal: 'FILL' }),
      ...(desc ? [t(desc, 12, 'Regular', C.n40, { layoutSizingHorizontal: 'FILL' })] : [])])]));
// pts: orthogonal points in frame coordinates, last point = arrowhead tip.
const connector = (pts, label, lx, ly, dashed = false) => {
  const xs = pts.map((q) => q[0]), ys = pts.map((q) => q[1]);
  const minX = Math.min(...xs) - 8, minY = Math.min(...ys) - 8, w = Math.max(...xs) + 8 - minX, h = Math.max(...ys) + 8 - minY;
  const r = pts.map(([a, b]) => [a - minX, b - minY]);
  const [x1, y1] = r[r.length - 2], [x2, y2] = r[r.length - 1], ang = Math.atan2(y2 - y1, x2 - x1);
  const bx = x2 - 11 * Math.cos(ang), by = y2 - 11 * Math.sin(ang);
  const a = [bx + 6 * Math.sin(ang), by - 6 * Math.cos(ang)], b = [bx - 6 * Math.sin(ang), by + 6 * Math.cos(ang)];
  wires.push($fig.svg(`<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" fill="none" xmlns="http://www.w3.org/2000/svg">` +
    `<path d="M ${r.map((q) => q.join(' ')).join(' L ')}" stroke="#014486" stroke-width="2" ${dashed ? 'stroke-dasharray="6 5"' : ''} stroke-linejoin="round"/>` +
    `<path d="M ${x2} ${y2} L ${a[0]} ${a[1]} L ${b[0]} ${b[1]} Z" fill="#014486"/></svg>`, { x: minX, y: minY }));
  if (label) pills.push($fig.autoLayout({ x: lx, y: ly, layoutMode: 'HORIZONTAL', paddingTop: 4, paddingBottom: 4, paddingLeft: 8,
    paddingRight: 8, cornerRadius: 999, fills: p(C.n100), strokes: p(C.n80), strokeWeight: 1 }, [t(label, 11, 'Bold', C.blue20)]));
};
// Assemble in z-order (boundaries/cards, then wires, then label pills on top):
// $fig.frame({ name: 'A — Solution architecture', x: 0, y: 0, width: 2600, height: 1520, fills: p(C.n100), clipsContent: true },
//   [...nodes, ...wires, ...pills]).screenshot({ scale: 0.5 });

// ---------- AFTER BUILDING: click-through navigation between views ----------
// Make the headline diagram the hub: underline component names and link them to their drill-down
// frame; add a back link to every detail frame. NODE hyperlinks work in view and present mode.
/*
await figma.loadFontAsync({ family: 'Salesforce Sans', style: 'Bold' });
const HUB = '<SOLUTION_FRAME_ID>';
const MAP = { 'Prompt templates': '<TEMPLATE_VIEW_ID>', 'Lens engine': '<ENGINE_VIEW_ID>' };   // card name -> frame id
const hub = await figma.getNodeByIdAsync(HUB);
for (const n of hub.findAll((x) => x.type === 'TEXT' && MAP[x.characters])) {
  n.hyperlink = { type: 'NODE', value: MAP[n.characters] }; n.textDecoration = 'UNDERLINE';
}
for (const id of ['<DETAIL_FRAME_ID>']) {               // back link, absolutely positioned top-right
  const f = await figma.getNodeByIdAsync(id);
  const b = figma.createText(); b.fontName = { family: 'Salesforce Sans', style: 'Bold' };
  b.characters = '\u2190 Solution architecture'; b.fontSize = 13; f.appendChild(b);
  b.layoutPositioning = 'ABSOLUTE'; b.x = f.width - 220; b.y = 12;
  b.setRangeHyperlink(0, b.characters.length, { type: 'NODE', value: HUB });
  b.setRangeTextDecoration(0, b.characters.length, 'UNDERLINE');
}
*/
// Add a "templates" view when the solution uses prompt templates: one row per template with
// caller, each input <- Apex that builds it <- objects/index it reads, retriever in the template,
// model, and where the result goes. It answers "what does this template read?" in one place.

// ---------- AFTER BUILDING: wrap long code names at word boundaries ----------
// Long identifiers (AcmeOfficialKnowledgeRetrievalProvider) otherwise break mid-word. Inserting a
// zero-width space at camelCase / underscore boundaries makes them wrap cleanly. Note in the README
// that names should be copied from code, not from Figma (the hidden characters break grep).
/*
await figma.loadFontAsync({ family: 'Salesforce Sans', style: 'Bold' });
const ZW = '\u200B';
const brk = (s) => s.replace(/([a-z0-9])([A-Z])/g, '$1' + ZW + '$2').replace(/_(?!\u200B)/g, '_' + ZW);
for (const id of ['<FRAME_ID>']) {
  const f = await figma.getNodeByIdAsync(id);
  for (const n of f.findAll((x) => x.type === 'TEXT' && x.fontName.style === 'Bold' && x.fontSize <= 13 &&
    !/\s/.test(x.characters) && x.characters.length > 16 && !x.characters.includes(ZW))) n.characters = brk(n.characters);
}
*/

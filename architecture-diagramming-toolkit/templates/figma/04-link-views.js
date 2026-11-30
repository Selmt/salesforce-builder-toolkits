// 04 — Click-through navigation. Run after all views exist (figma-use skill first). Uses the raw
// Plugin API because hyperlinks need real text nodes. Frame ids come from the `created` result of
// each builder call (or get_metadata).
//
// Effects:
//  - On the hub (view A), card names listed in HUB_LINKS become underlined links to their view.
//  - TEXT_LINKS: in the listed frames, any bold text matching a regex links to a target frame
//    (e.g. template names in use-case views -> view P; provider classes -> engine view).
//  - ROW_LINKS: in view P, each "row: <template>" links its template name to the use-case view.
//  - Every frame in BACK_LINK_FRAMES gets "<- Solution architecture  •  Prompt templates" top-right.

const HUB = '<A_FRAME_ID>';
const P = '<P_FRAME_ID>';                       // prompt-template view, or null
const HUB_LINKS = {                             // exact card name on A -> frame id
  'Prompt templates': P,
  'Lens engine': '<ENGINE_VIEW_ID>',
};
const TEXT_LINKS = [                            // { frames, regex, target }
  { frames: ['<USE_CASE_VIEW_ID>'], regex: '^Acme_[A-Za-z_]+$', target: P },
  { frames: ['<USE_CASE_VIEW_ID>'], regex: '^Acme[A-Za-z]*(Provider|Orchestrator|Guard|Runner)$', target: '<ENGINE_VIEW_ID>' },
];
const ROW_LINKS = { /* 'Acme_Case_Summary': '<USE_CASE_VIEW_ID>' */ };
const BACK_LINK_FRAMES = ['<DETAIL_FRAME_ID>'];

// ---------- no edits needed below ----------
await figma.loadFontAsync({ family: 'Salesforce Sans', style: 'Bold' });
await figma.loadFontAsync({ family: 'Salesforce Sans', style: 'Regular' });
const link = (n, id) => { n.hyperlink = { type: 'NODE', value: id }; n.textDecoration = 'UNDERLINE'; };
const plain = (s) => s.replace(/\u200B/g, '');
const report = { hub: 0, text: 0, rows: 0, back: 0, missing: [] };
const hub = await figma.getNodeByIdAsync(HUB);
for (const n of hub.findAll((x) => x.type === 'TEXT')) {
  const id = HUB_LINKS[plain(n.characters)];
  if (id) { link(n, id); report.hub++; }
}
const sub = hub.findOne((x) => x.type === 'TEXT' && x.fontSize === 16 && x.fontName.style === 'Regular');
if (sub && !sub.characters.includes('Click an underlined')) sub.characters += '  Click an underlined component to open its detail view.';
for (const rule of TEXT_LINKS) {
  const re = new RegExp(rule.regex);
  for (const fid of rule.frames) {
    const f = await figma.getNodeByIdAsync(fid);
    if (!f) { report.missing.push(fid); continue; }
    for (const n of f.findAll((x) => x.type === 'TEXT' && x.fontName.style === 'Bold' && re.test(plain(x.characters)))) { link(n, rule.target); report.text++; }
  }
}
if (P) {
  const pf = await figma.getNodeByIdAsync(P);
  for (const row of pf.findAll((x) => x.type === 'FRAME' && x.name.startsWith('row: '))) {
    const tpl = row.name.slice(5), target = ROW_LINKS[tpl];
    if (!target) continue;
    for (const n of row.findAll((x) => x.type === 'TEXT' && (plain(x.characters) === tpl || x.characters.startsWith('-> view')))) link(n, target);
    report.rows++;
  }
  const back = pf.findOne((x) => x.type === 'TEXT' && x.characters.startsWith('<- Back'));
  if (back) link(back, HUB);
}
for (const id of BACK_LINK_FRAMES) {
  const f = await figma.getNodeByIdAsync(id);
  if (!f) { report.missing.push(id); continue; }
  if (f.findOne((x) => x.name === 'nav links')) continue;
  const b = figma.createText();
  b.fontName = { family: 'Salesforce Sans', style: 'Bold' };
  b.characters = P ? '<- Solution architecture   •   Prompt templates' : '<- Solution architecture';
  b.fontSize = 13; b.fills = [{ type: 'SOLID', color: { r: 0.004, g: 0.267, b: 0.525 } }]; b.name = 'nav links';
  f.appendChild(b);
  if (f.layoutMode && f.layoutMode !== 'NONE') b.layoutPositioning = 'ABSOLUTE';
  b.x = f.width - (P ? 340 : 200); b.y = 12;
  b.setRangeHyperlink(0, 23, { type: 'NODE', value: HUB }); b.setRangeTextDecoration(0, 23, 'UNDERLINE');
  if (P) { b.setRangeHyperlink(29, b.characters.length, { type: 'NODE', value: P }); b.setRangeTextDecoration(29, b.characters.length, 'UNDERLINE'); }
  report.back++;
}
return report;

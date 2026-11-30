// 03 — Per-use-case component views (C4 Level 3). One frame per entry in VIEWS; up to 4 per
// `use_figma` call (5-screenshot limit). Left to right = one request:
// UI -> Apex -> inputs + providers -> prompt template -> grounding data -> model + guard -> writes + audit.
// Every name must exist in the code (scripts/sf-extract-wiring.sh, scripts/sf-template-matrix.py).
// Kinds: b = build, p = platform, c = control, d = data, o = off / existing (dashed).

const PRODUCT = '<PRODUCT>';
const DATE = '<DATE>';
const MODEL = [['Einstein Trust Layer', 'Salesforce platform', '', 'p'], ['Claude Sonnet 4.6', '<model api name>', '', 'p']];
const GUARD = ['<OutputGuard>', 'Apex', 'Required keys + verbatim quotes', 'c'];
const AUDIT = [['<Suggestion__c>', 'Custom object', 'Proposal, confidence, decision', 'd']];
const VIEWS = [
  {
    name: '15 — UC1: <use case>', x: 0, y: 0, uc: 'UC1 <use case>',
    title: '<Use case>: <what it does in one line>',
    question: '<Which providers, index and data ground this result?>',
    writeClass: 'W2', writeNote: '<Which field is written, by which method, after which confirmation>',
    cols: [
      [['<lwcName>', 'LWC', '<purpose>']],
      [['<Service>', 'Apex', "runLens('<Lens>')"]],
      [['<Context>', 'Apex', 'CaseContext'], ['<RetrievalProvider>', 'Grounding', '<PromptInput>']],
      [['<Template_Name>', 'Prompt Builder', '<what it produces>']],
      [['<Index__dlm>', 'Data 360 hybrid index', '', 'd']],
      [...MODEL, GUARD],
      [['<Object.Field__c>', 'W2, user mode', '', 'c'], ...AUDIT],
    ],
  },
];

// ---------- builder (no edits needed below) ----------
const V = { blue50: '33dd42199d0fd08dcc46f7e590b6f351eb1ed29a', blue95: 'b81a2f9456ded76a262eb799e71f7abccae64fda', blue20: '861c335b26a0f9d644a157a38cd958e3994f41bf', green50: 'a282000dbf9bb87953692f4891b9991fb5311190', green95: '62fea2e066d2d9470c5010fcde5fec35c840ff3e', orange50: '0cedd5a76a8ea0c1f99cf0f4b4d0aa23a6f2f9dd', orange95: '0aa4b302143403d29e188983d14f9f1f8f702a31', n100: 'd7cc18579fd6fdd7b6d53333244beb8d88e21ccf', n95: '18e687777d9ec8f5fa171db0722ad61d14c8509e', n80: '0756c27d73cd4d819259d3645ef4d4e7ae43d42b', n40: '7677d6ef4c275a63d2a94c565cfdfcc8c87613c0', n10: '8aed9c9bbd7e5d662ee8e83823504f4a5af5fbed' };
const C = Object.fromEntries(Object.entries(V).map(([k, v]) => [k, $fig.getVar(v)]));
const p = (v) => [{ type: 'SOLID', color: v }];
const t = (s, z, w, c, o = {}) => $fig.text({ characters: s, fontName: { family: 'Salesforce Sans', style: w }, fontSize: z, fills: p(c), ...o });
const ZW = '\u200B';
const brk = (s) => (/\s/.test(s) || s.length <= 16) ? s : s.replace(/([a-z0-9])([A-Z])/g, '$1' + ZW + '$2').replace(/_/g, '_' + ZW);
const K = { b: [C.green95, C.green50, C.green50], p: [C.blue95, C.blue50, C.blue20], c: [C.orange95, C.orange50, C.orange50], d: [C.n95, C.n40, C.n10], o: [C.n100, C.n80, C.n40] };
const comp = ([name, type, purpose, kind = 'b']) => {
  const [bg, st, fg] = K[kind];
  return $fig.autoLayout({ layoutMode: 'VERTICAL', layoutSizingHorizontal: 'FILL', itemSpacing: 3, paddingTop: 9, paddingRight: 10, paddingBottom: 9, paddingLeft: 10, fills: p(bg), strokes: p(st), strokeWeight: 1, ...(kind === 'o' ? { dashPattern: [5, 4] } : {}), cornerRadius: 8 },
    [t(brk(name), 13, 'Bold', fg, { layoutSizingHorizontal: 'FILL' }), t(`[${type}]`, 10, 'Bold', C.n40, { layoutSizingHorizontal: 'FILL' }), ...(purpose ? [t(purpose, 11, 'Regular', C.n40, { layoutSizingHorizontal: 'FILL' })] : [])]);
};
const HEAD = ['1  UI', '2  APEX', '3  INPUTS + PROVIDERS', '4  PROMPT TEMPLATE', '5  GROUNDING DATA', '6  MODEL + GUARD', '7  WRITES + AUDIT'];
const AR = ['Apex /\nInvocable', 'builds\ninputs', 'prompt\ninputs', 'retrieval', 'Connect\nAPI', 'JSON\nresult'];
const col = (i, items) => $fig.autoLayout({ layoutMode: 'VERTICAL', layoutSizingHorizontal: 'FILL', layoutSizingVertical: 'FILL', itemSpacing: 7, paddingTop: 11, paddingRight: 9, paddingBottom: 11, paddingLeft: 9, fills: p(C.n100), strokes: p(C.n80), strokeWeight: 1, cornerRadius: 12 }, [t(HEAD[i], 11, 'Bold', C.blue20, { layoutSizingHorizontal: 'FILL' }), ...items.map(comp)]);
const arr = (l) => $fig.autoLayout({ layoutMode: 'VERTICAL', width: 52, layoutSizingVertical: 'FILL', primaryAxisAlignItems: 'CENTER', counterAxisAlignItems: 'CENTER', itemSpacing: 3 }, [t('\u2192', 22, 'Bold', C.blue50), t(l, 9, 'Regular', C.n40, { textAlignHorizontal: 'CENTER', width: 52 })]);
for (const o of VIEWS) {
  const row = [];
  o.cols.forEach((items, i) => { row.push(col(i, items)); if (i < o.cols.length - 1) row.push(arr(AR[i])); });
  const body = $fig.autoLayout({ layoutMode: 'VERTICAL', layoutSizingHorizontal: 'FILL', layoutSizingVertical: 'FILL', itemSpacing: 10, paddingTop: 14, paddingRight: 14, paddingBottom: 14, paddingLeft: 14, fills: p(C.blue95), cornerRadius: 16 }, [
    $fig.autoLayout({ layoutMode: 'HORIZONTAL', layoutSizingHorizontal: 'FILL', layoutSizingVertical: 'FILL', itemSpacing: 2 }, row),
    $fig.autoLayout({ layoutMode: 'HORIZONTAL', layoutSizingHorizontal: 'FILL', itemSpacing: 10, paddingTop: 10, paddingBottom: 10, paddingLeft: 14, paddingRight: 14, fills: p(o.writeClass === 'W0' ? C.n100 : C.orange95), strokes: p(C.n80), strokeWeight: 1, cornerRadius: 10 }, [t(o.writeClass, 14, 'Bold', C.orange50), t(o.writeNote, 13, 'Regular', C.n40, { layoutSizingHorizontal: 'FILL' })])]);
  const hdr = $fig.autoLayout({ layoutMode: 'VERTICAL', layoutSizingHorizontal: 'FILL', itemSpacing: 8, paddingBottom: 14 }, [
    $fig.autoLayout({ layoutMode: 'HORIZONTAL', layoutSizingHorizontal: 'FILL', primaryAxisAlignItems: 'SPACE_BETWEEN' }, [t(PRODUCT + '  \u2022  ' + o.uc, 18, 'Bold', C.blue50), t('C4 Level 3 component  \u2022  Deployed code  \u2022  ' + DATE, 16, 'Regular', C.n40)]),
    t(o.title, 34, 'Bold', C.n10), t('Developers  |  ' + o.question, 17, 'Regular', C.n40, { layoutSizingHorizontal: 'FILL' })]);
  const ftr = $fig.autoLayout({ layoutMode: 'HORIZONTAL', layoutSizingHorizontal: 'FILL', primaryAxisAlignItems: 'SPACE_BETWEEN', paddingTop: 12 }, [t('LEFT TO RIGHT = ONE REQUEST', 13, 'Bold', C.blue50), t('Green = build  \u2022  Blue = platform  \u2022  Amber = control  \u2022  Grey = data  \u2022  Dashed = off / existing', 13, 'Regular', C.n40)]);
  $fig.autoLayout({ name: o.name, x: o.x, y: o.y, width: 1600, height: 900, layoutMode: 'VERTICAL', paddingTop: 34, paddingRight: 44, paddingBottom: 26, paddingLeft: 44, fills: p(C.n100), strokes: p(C.n80), strokeWeight: 1, cornerRadius: 20, clipsContent: true }, [hdr, body, ftr]).screenshot({ scale: 0.42 });
}

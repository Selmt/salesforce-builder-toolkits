// 02 — Prompt templates: inputs, data and Apex (view P). Paste into one `use_figma` call (figma-use
// skill first). Generate ROWS with:
//   python3 <toolkit>/scripts/sf-template-matrix.py <Prefix_> --figma rows.js
// then review every row against the code and fill `used` (what consumes the result, write class).
// Columns: template | called by | input <- built by (Apex) <- reads | retriever in template | model | result used by.

const SPEC = {
  name: 'P — Prompt templates: inputs, data and Apex',
  x: 2700, y: 0, width: 2480,
  kicker: '<PRODUCT>  •  Prompt templates',
  title: 'Prompt templates: what each one reads, and which Apex builds it',
  subtitle: 'Developers  |  Every template also receives its record input (passed by the prompt runner via the Connect API). Names verified against force-app, <DATE>.',
  note: 'Grey input rows are built but switched off. Amber model = template pins no model, so the org default is used.',
};
// [template, viewLabel, calledBy, inputs[[input, builtBy, reads, off?]], retriever, model, usedBy]
const ROWS = [
  ['Acme_Case_Summary', '25', 'AcmeAiService.runLens', [['CaseContext', 'AcmeContext.build', 'Case, EmailMessage']], 'none', 'Claude Sonnet 4.6', 'AcmeOutputGuard -> AI_Case_Summary__c (W2)'],
  ['Acme_Qualification', '19', 'AcmeOrchestrator -> AcmePromptProvider', [['CaseContext', 'AcmeContext.build', 'Case, EmailMessage'], ['SimilarContext', 'AcmeIndexRetrievalProvider', 'Example_index__dlm (hybrid)'], ['ProcedureContext', 'AcmeProcedureProvider (OFF)', 'Procedure_index__dlm', true]], 'File_Procedures_Lib (Data Library)', 'org default', 'applyQualification (W2)'],
];

// ---------- builder (no edits needed below) ----------
const V = { blue50: '33dd42199d0fd08dcc46f7e590b6f351eb1ed29a', blue95: 'b81a2f9456ded76a262eb799e71f7abccae64fda', blue20: '861c335b26a0f9d644a157a38cd958e3994f41bf', green50: 'a282000dbf9bb87953692f4891b9991fb5311190', orange50: '0cedd5a76a8ea0c1f99cf0f4b4d0aa23a6f2f9dd', n100: 'd7cc18579fd6fdd7b6d53333244beb8d88e21ccf', n80: '0756c27d73cd4d819259d3645ef4d4e7ae43d42b', n40: '7677d6ef4c275a63d2a94c565cfdfcc8c87613c0', n10: '8aed9c9bbd7e5d662ee8e83823504f4a5af5fbed' };
const C = Object.fromEntries(Object.entries(V).map(([k, v]) => [k, $fig.getVar(v)]));
const p = (v) => [{ type: 'SOLID', color: v }];
const t = (s, z, w, c, o = {}) => $fig.text({ characters: s, fontName: { family: 'Salesforce Sans', style: w }, fontSize: z, fills: p(c), ...o });
const COLS = [['TEMPLATE  (click -> use-case view)', 330], ['CALLED BY', 300], ['PROMPT INPUT  <-  BUILT BY (APEX)  <-  READS', 980], ['RETRIEVER IN TEMPLATE', 260], ['MODEL', 150], ['RESULT USED BY', 380]];
const cell = (content, w, fill) => $fig.autoLayout({ layoutMode: 'VERTICAL', width: w, layoutSizingVertical: 'FILL', itemSpacing: 5, paddingTop: 10, paddingBottom: 10, paddingLeft: 12, paddingRight: 12, fills: fill ? p(fill) : [] }, content);
const inp = (name, apex, reads, off = false) => $fig.autoLayout({ layoutMode: 'HORIZONTAL', layoutSizingHorizontal: 'FILL', itemSpacing: 8 }, [
  t(name, 12, 'Bold', off ? C.n40 : C.blue20, { width: 150 }), t('<-  ' + apex, 12, 'Regular', off ? C.n40 : C.n10, { width: 430 }), t('<-  ' + reads, 12, 'Regular', C.n40, { layoutSizingHorizontal: 'FILL' })]);
const head = $fig.autoLayout({ layoutMode: 'HORIZONTAL', layoutSizingHorizontal: 'FILL', fills: p(C.blue20), cornerRadius: 8 }, COLS.map(([h, w]) => cell([t(h, 12, 'Bold', C.n100)], w)));
const body = ROWS.map((r, i) => {
  const [tpl, view, caller, inputs, retr, model, used] = r;
  const isDefault = /org default/i.test(model);
  return $fig.autoLayout({ name: 'row: ' + tpl, layoutMode: 'HORIZONTAL', layoutSizingHorizontal: 'FILL', fills: p(i % 2 ? C.blue95 : C.n100), strokes: p(C.n80), strokeWeight: 1, strokeTopWeight: 0, strokeLeftWeight: 0, strokeRightWeight: 0, strokeBottomWeight: 1 }, [
    cell([t(tpl, 14, 'Bold', C.blue50), ...(view ? [t('-> view ' + view, 11, 'Bold', C.blue50)] : [])], 330),
    cell([t(caller, 12, 'Regular', C.n10, { width: 276 })], 300),
    cell(inputs.map((x) => inp(...x)), 980),
    cell([t(retr, 12, retr === 'none' ? 'Regular' : 'Bold', retr === 'none' ? C.n40 : C.green50, { width: 236 })], 260),
    cell([t(isDefault ? 'Org default' : model, 12, 'Regular', isDefault ? C.orange50 : C.n10, { width: 126 })], 150),
    cell([t(used, 12, 'Regular', C.n10, { width: 356 })], 380)]);
});
const hdr = $fig.autoLayout({ layoutMode: 'VERTICAL', layoutSizingHorizontal: 'FILL', itemSpacing: 8, paddingBottom: 16 }, [
  $fig.autoLayout({ layoutMode: 'HORIZONTAL', layoutSizingHorizontal: 'FILL', primaryAxisAlignItems: 'SPACE_BETWEEN' }, [t(SPEC.kicker, 16, 'Bold', C.blue50), t('<- Back to solution architecture', 14, 'Bold', C.blue50)]),
  t(SPEC.title, 32, 'Bold', C.n10), t(SPEC.subtitle, 15, 'Regular', C.n40, { layoutSizingHorizontal: 'FILL' })]);
$fig.autoLayout({ name: SPEC.name, x: SPEC.x, y: SPEC.y, width: SPEC.width, layoutMode: 'VERTICAL', paddingTop: 40, paddingRight: 48, paddingBottom: 36, paddingLeft: 48, fills: p(C.n100), strokes: p(C.n80), strokeWeight: 1, cornerRadius: 20 },
  [hdr, head, ...body, $fig.autoLayout({ layoutMode: 'VERTICAL', layoutSizingHorizontal: 'FILL', paddingTop: 16 }, [t(SPEC.note, 13, 'Regular', C.n40, { layoutSizingHorizontal: 'FILL' })])]).screenshot({ scale: 0.45 });

# 05 — Gotchas (symptom → cause → fix)

| Symptom | Cause | Fix |
|---|---|---|
| Send `NOT_SENT` "Message was missing a recipient email address" from a custom DMO | `KQ_*` relationship columns empty | Fill key qualifiers in the transform after creating relationships |
| `ObjectType 'X__dlm' doesn't exist` deploying an activation-triggered Flow | Start object ≠ segment root | Use the segment-on object |
| Flow `$Record` field access errors after a Wait | Cross-grain record typed as segment root | Keep same grain, or read only activation attributes |
| Landing page blank after clicking the email | Token carries a key the page's graph root cannot resolve (UA id, composite key) | Person-keyed send, or root the graph on the activated object |
| Landing page shows `undefined` | Bare `{!$dataGraph.x}` | Use `{!$Expression.Key}` / `fallback` helper |
| Landing page "Invalid Page" | Not published yet, or URL without `<urlName>-<contentKey>` | Publish; use full URL; wait for site cache |
| Page/form shows raw `<div class=…>` | HTML double-escaped on copy | `html.unescape` text/rawHtml before writing |
| CMS create `references sfdc_cms__brand/… null or marked for deletion` / `content key … not found` | Org-local brand/image refs | Use the target org's brand; strip images/background/favicon/reusable blocks |
| Publish: "Add all fields, then add a flow" | Form has no Flow | Create the Form-Triggered Flow |
| Publish: "has been edited, so it needs a new flow version" | Flow version older than the form edit, or already active | Deactivate → save Draft → publish form → publish page; headless: Tooling new version |
| Deploy of a Form Flow: "unexpected error … (391507478)" | Metadata API can't update Form Flows | Tooling `POST tooling/sobjects/Flow` `FullName <name>-<n>` |
| Tooling Flow: `Property 'dataSpace' not valid in version 64.0` | Old API | Use v68.0 |
| Tooling Flow: `invalid reference to "$Record.IndividualKey"` | `$Record` not available in Form Flows | Use `$Form.*` and a hidden id field |
| Flow still active after deploying `<status>Draft</status>` | Draft deploy adds a version | Tooling `activeVersionNumber: null` |
| Send Email element: "first element … Create Records or Subflow … recordId" | Form Flow sends need a known recipient record | Subflow returning `recordId` |
| Activation create: `Unrecognized field "filters"/"values"/"dataSpace"/"publishInterval"` | Output shapes or wrong field names | Use input field names (`dataSpaceName`); avoid `entityFilter`; segment update with minimal fields |
| Segment publish `Illegal Segment state: COUNTING` | Count after update still running | Poll until ACTIVE |
| Publish takes 10–15 min | Org publish queue busy | Poll the segment `publishStatus`, then the audience table |
| Submission not found anywhere | No save target; event not persisted | Save in the Form Flow |
| Invalid picklist value only fails at run time (e.g. Task Priority "Normal") | Org-specific picklists | Describe the object first |
| Account activation emailed the wrong contact | Contact point = lowest id by default | Choose a grain with one person per row, or order `filterLimit` deliberately |
| Flow decision on a Data Graph field below the root always takes the same branch | Flat path `$Record.<Node>__dlm.<Field>__c` on a list node (deploys fine, evaluates nothing useful) | Container + `aggregationOperator` Count on `$Record.<Node>__dlm`, inner condition on the field, `>= 1` (runbook 04, Oct 2026) |
| Segment-triggered Flow ran, Send element 0 executions | Segment published once (NoRefresh) before the person existed | Republish the segment after the record exists, then rerun (support, Aug 2026) |
| Marketer can't change headline on a reused library block | `emailFragment` is linked; no local unlock | Template + Controlled Editing middle; keep header/footer linked |
| Agentic Content ignores the Email Library / custom blocks | Agent freestyles from brief + brand; emailFragment not an input yet | Assemble via template/API; use agent for copy in unlocked middle only |
| Winter '27 "Reuse Agentic Content Blocks" still doesn't use library | That note is Multi-Channel Blocks, not `emailFragment` | Don't promise MCB = Email Library modules |
| Outlook broken on native-only email; can't fix CSS | No per-client CSS/VML on native components | HTML modules with fallbacks for heroes; `render_check.py` on test send |

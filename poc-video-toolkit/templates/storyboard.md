# <Demo title>

## Brief

- Audience:
- Executive problem:
- Business outcome:
- Call to action:
- Source project:
- Demo environment:
- Hard constraints:
- Assumptions:
- Series journey and persona handoff:
- Persona → business trigger → decision → action → outcome:
- Connected context carried across prompts:
- Channel (Salesforce direct agent / Salesforce Coworker delegation / Slack):
- Required explicit entity/record context:
- Required demo-data proof points:
- Planned writes and approval gate:

## Evidence matrix

| Claim | Persona | Channel | Evidence level | Capture source | Expected end state | Write risk | Disclosure |
| --- | --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  | Read-only |  |

## Storyboard

| Time | Screen and action | Exact narration | Proof point | Evidence/disclosure | Privacy risk | Transition |
| --- | --- | --- | --- | --- | --- | --- |
| 0:00–0:20 | Title and problem context |  |  |  |  |  |
| 0:20–0:45 | Solution overview |  |  |  |  |  |
| 0:45–3:45 | End-to-end proof |  |  |  |  |  |
| 3:45–4:20 | Outcome and safeguards |  |  |  |  |  |
| 4:20–4:30 | Next step |  |  |  |  |  |

## Production checklist

Use the complete checklist in
`PLAYBOOK.md` (§12); record production-specific results here.

### Preflight

- [ ] Storyboard is a connected persona-trigger-decision-action-outcome journey
- [ ] Exact narration approved
- [ ] Every claim has an evidence level and truthful disclosure
- [ ] Demo data and initial state verified; chosen context is not empty
- [ ] Notifications and sensitive windows hidden
- [ ] Every shot rehearsed with an expected end state
- [ ] Channel, capture browser PID/display, authenticated host marker, and current
      record verified
- [ ] Visible agent header and greeting match the per-page session manifest
- [ ] Entity-dependent prompts contain explicit approved context
- [ ] Each prompt builds on the previous response
- [ ] Write actions are absent or have explicit per-take caps, preview,
      confirmation, duplicate check, and cleanup plan
- [ ] Capture and FFmpeg smoke test passed
- [ ] `templates/capture-runbook.md` hard gates completed

### Capture and edit

- [ ] Launcher, input acceptance, queue/processing, and completion recorded separately
- [ ] Entity context appears in each accepted entity-dependent prompt
- [ ] Every live take shows prompt, submit, wait/progress, completed render, and
      natural full-response review
- [ ] Partial/blocked takes state exactly what completed; no result was fabricated
- [ ] Internal conversation scrolling is readable and reaches the bottom
- [ ] Context closed and selected recording path verified
- [ ] Silent proof cuts approved before narration/editing
- [ ] Voice auditions completed; selected narration generated and human-reviewed
- [ ] Captions are complete, readable, and semantically timed
- [ ] Superseded cuts quarantined and release candidate selected

### QA and release

- [ ] Output is 1280x720, SAR 1:1, H.264/AAC
- [ ] Full audio/video decode passed
- [ ] Motion/static-frame and scene-change checks passed with real wait time annotated
- [ ] Audio peaks/clipping, long silence, duration, and effective WPM reported
- [ ] Objective audio checks and human listening reported separately
- [ ] Final duration below five minutes
- [ ] Final video checked for sensitive content and unsupported claims
- [ ] Systematic sampled-frame OCR and targeted high-risk frame review completed
- [ ] Contact sheet, captions, overlays, filenames, and metadata scanned
- [ ] Reproduction commands and accepted deviations documented
- [ ] `templates/qa-acceptance.md` completed

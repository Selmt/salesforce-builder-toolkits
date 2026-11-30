# <Demo title> — Capture Runbook

Keep environment-specific values, record IDs, process details, and diagnostics
private and ignored. This runbook records outcomes without exposing secrets or PII.

## Session manifest

| Window/page | Browser PID/context | Display | Host/context marker | Current record type | Visible agent/channel | Last milestone | Write status |
| --- | --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  | Not launched | Read-only |

## Hard gates before Record

- [ ] Connected persona-trigger-decision-action-outcome story is approved.
- [ ] Candidate demo record was inspected and contains every required proof point.
- [ ] Intended capture browser PID and designated display are verified.
- [ ] Expected non-secret host/context marker and current record are visible.
- [ ] Visible panel header and greeting/context match the expected agent; hidden
      duplicate DOM elements were ignored.
- [ ] Prompt depends on the prior response and has a rehearsed expected end state.
- [ ] Composer resolves to exactly one visible, bounded field inside the intended
      panel.
- [ ] All controls use role/name/label or stable visible handles; no fixed coordinate
      targets a Salesforce business control.
- [ ] Ambiguity and sensitive-action denylist checks pass.
- [ ] Completion contract and internal conversation scroll container are identified.
- [ ] Take is read-only, or the exact write/cap, safe demo record, unique
      `[DEMO VIDEO]` subject, preview, confirmation, duplicate check, private ID
      tracking, and cleanup plan are approved.
- [ ] Recorder process is active and writing to this run's path.
- [ ] Operator acknowledged exclusive mouse/keyboard control.

Do not record or enter a prompt until every gate passes.

## Per-take contract

| Take | Prompt purpose | Prior-turn dependency | Expected result | Write authorization/cap | Completion evidence | Scroll evidence | Media result |
| --- | --- | --- | --- | --- | --- | --- | --- |
|  |  |  | Read-only | None |  |  |  |

Required live milestones:

1. launcher success;
2. input acceptance and visible submission;
3. authentic queue/processing state;
4. send re-enabled, no spinner/typing indicator, stable final container, and
   unchanged final text over the stability window;
5. natural review of the complete response.

For long answers, scroll the visible internal conversation container in animated
80–140 px increments over 0.7–1.2 seconds. Move 45–60% of the viewport per section,
pause 1.5–2.5 seconds at meaningful content, and hold the bottom for 2–3 seconds.
Log `scrollTop/clientHeight/scrollHeight` progression. If content fits, hold it.

## Parallel-window rules

- [ ] Every page has independent agent identity, composer, completion, and scroll
      tracking.
- [ ] Every cropped quadrant remains readable at delivery resolution.
- [ ] Shared/global agent selection is avoided with isolated contexts or sequential
      capture.
- [ ] Background throttling and hidden inputs are handled per page.
- [ ] Warmed requests do not replace recorded prompt submission.

## Stop-the-line incidents

Stop immediately for wrong browser/PID/display, wrong visible agent/context/record,
ambiguous or unsafe targeting, unintended modal, unapproved write risk, recorder
failure, global-page scrolling, clipped response, or loss of operator control.

If an unintended modal opens:

1. enter and save nothing;
2. close via named `Cancel`;
3. verify with a read-only query/audit that no record was created;
4. do not auto-delete anything.

Queue minor visual adjustments for the next safe boundary. Timebox selector
investigation and capture an already-active safe flow first when appropriate.

## Handoff

- Browser/CDP state and intended PID:
- Display geometry and recorded display:
- Active record type/context and visible agent:
- Recorder/capture processes and verified status:
- Artifacts created and media checks:
- Known unsafe scripts/selectors:
- Write authorization, observed writes, private cleanup record:
- Adjustment queue:
- Exclusive operator control released at:

A model/context reset requires a safely stopped fresh worker with this handoff.
Do not report capture running until the recorder is verified active. Do not report
a take complete until media exists and passes decode, motion, and full-response
scroll checks.

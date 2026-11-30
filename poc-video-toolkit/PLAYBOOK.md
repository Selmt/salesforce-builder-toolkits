# Agentforce POC Video Production Playbook

This playbook captures reusable practices for producing truthful, polished
Agentforce proof-of-concept videos. It is deliberately client-neutral. Production
briefs, recordings, screenshots, exports, and environment-specific details belong
in ignored artifact directories, not in this document.

## Non-negotiable principles

1. **Plan the connected story before capturing UI.** Treat a video series as one
   business journey told through distinct personas, not as unrelated feature tours.
2. **Reserve “live” for continuous interaction evidence.** A live take visibly
   includes prompt entry, submission, processing, completed response rendering, and
   human-readable scrolling. A screenshot sequence, card slideshow, screenshot
   timelapse, static B-roll, or Ken Burns animation is an animatic.
3. **Keep channels distinct.** A direct Salesforce agent, an orchestration layer,
   and Slack demonstrate different interaction models.
4. **Treat capture failures as capture failures.** A disabled input, timeout, stale
   page, or incomplete session does not prove that an agent is unavailable.
5. **Never fabricate success.** Preserve and disclose blocked captures. Change the
   script, evidence label, or release scope instead of inventing a result.
6. **Do not create side effects for footage.** Use approved demo data. Any CRM,
   Data 360, message, or other write requires explicit human confirmation.
7. **Sanitize source and output.** Privacy review is required before and after
   rendering.
8. **Wrong identity or unsafe targeting stops the line.** Do not type or click until
   the visible browser, org/context, active agent, and semantic target all pass.
9. **Proof precedes polish.** Deliver a silent proof cut for human approval before
   generating final narration or beginning editorial treatment.

## 1. Plan-first business storytelling

### Design the series as one journey

Start with a series-level brief before creating individual storyboards:

- business problem, stakes, and desired outcome;
- intended audience and call to action;
- connected personas and the moment each one enters the journey;
- facts or context passed from one persona/channel to the next;
- one capability and proof point per scene;
- evidence source and evidence level for every claim;
- state-reset requirements and write risks;
- opening promise and closing outcome for the whole series.

Each video should stand alone but advance the same story. A useful sequence is:

1. a customer- or field-facing persona discovers a need;
2. a seller or service persona receives grounded context;
3. an orchestrator coordinates work across systems or people;
4. a specialist validates, acts, or explains the outcome;
5. the final scene closes the loop with safeguards and a next step.

Ordering capabilities is not a story. Every scenario needs a persona, business
trigger, decision, action, and outcome. Avoid repeating the same generic agent
response for several personas. Give each persona a distinct decision, input, and
business outcome. Use consistent names only when they are fictional, approved, and
free of personal data.

### Reusable Agentforce story patterns

- **Seller journey:** begin on a data-rich Account page and keep useful account
  context visible behind the assistant. Maintain one approved account/contact
  context through account situation → right contact → intent/engagement → call
  preparation → post-call log → follow-up task. Every prompt must build on the
  previous response.
- **Coworker:** native work → visible specialist delegation → action proposal.
  Delegation must be visible rather than merely asserted in narration.
- **Adoption:** understand → benchmark → diagnose → 30-day improvement → correct a
  false premise → leadership decision.
- **Data/segmentation:** business objective → data discovery → analysis → criteria
  → preview/quality → confirmation → draft creation. Creation, activation, and
  publication are separate authorization boundaries.
- **Behind the scenes:** trace one visible business result through routing,
  prompt/grounding, Flow or Apex, write guardrails, and observability/versioning.
  Do not tour unrelated metadata.

Before capture, inspect candidate demo records and reject empty contexts. Validate
the required opportunities, market-share or equivalent business measures, useful
contacts, engagement, activities/cases, and assets. Record the chosen neutral
context in the private session manifest; never discover missing demo data mid-take.

### Write the claim-evidence map first

Before narration, record each intended claim in an evidence matrix:

| Claim | Persona | Channel | Evidence level | Capture source | Expected end state | Write risk | Disclosure |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Generic business claim | Role | Direct agent | Live authenticated | Approved demo org | Visible grounded answer | Read-only | None |

If evidence is unavailable, weaken or remove the claim. Do not compensate with
confident narration.

### Storyboard at two levels

Maintain:

- a **series board** for continuity, handoffs, terminology, and total narrative;
- a **video board** for exact scenes, narration, evidence, transitions, and timing.

For every scene specify:

- start/end time and duration budget;
- screen state before the action;
- exact action and expected end state;
- exact narration and proof point;
- evidence level and on-screen disclosure;
- privacy risks and crop/redaction plan;
- retry/reset instructions;
- transition to the next persona or channel.

## 2. Evidence levels and truthful labeling

Use these four evidence levels consistently in the brief, manifest, storyboard,
captions, and final cut.

### A. Live authenticated capture

The interaction is recorded in an authenticated environment and the displayed
response is produced during that capture.

- Labeling: no special label is required unless viewers could mistake demo data for
  production data. A small `Live demo in approved environment` label is acceptable.
- Requirements: verify environment, session, input readiness, expected end state,
  and completion. Continuously show prompt entry, submit, authentic progress/wait,
  completed response rendering, and natural human-readable review of the full
  response.
- Do not cut around an error in a way that implies the failed request succeeded.
- Real model wait time may be visually static and is still authentic. Distinguish it
  from fabricated static imagery by preserving the submission/progress context.

A screenshot sequence, Pillow-card slideshow, screenshot timelapse, static B-roll,
or Ken Burns animation is an **animatic**, not a live demo, regardless of motion
effects. Audit static-frame percentage and scene-change distribution during QA, but
interpret long static intervals against the recorded model wait state.

### B. Narrated authenticated B-roll

The UI is genuinely authenticated, but the narration explains a prior, rehearsed,
or separately captured result rather than claiming a live response at that moment.

- Labeling: `Authenticated product footage — narrated demonstration`.
- Use for stable navigation, setup context, and transitions.
- Do not narrate a specific result unless that result is visible or separately
  supported.

### C. Conceptual material

The visual explains intended architecture, flow, or future-state behavior and is
not product evidence.

- Labeling: `Conceptual flow` or `Architecture illustration`.
- Keep product chrome out unless it is clearly a mockup.
- Use conditional language such as “can route” or “is designed to,” not “did.”

### D. Illustrative material

The visual is a representative reconstruction, mock response, title card, or
fictional example.

- Labeling: `Illustrative example — not a live result`.
- Distinguish it visually from authenticated capture.
- Never style fabricated text to look indistinguishable from a live agent response.

Evidence labels must remain readable long enough to understand. Include the same
meaning in captions when viewers may not notice the visual label.

## 3. Channels are not interchangeable

### Direct Salesforce single-agent surface

Use the Salesforce agent launcher/picker and conversation panel when proving one
agent's native, authenticated experience. Verify:

- the expected Salesforce instance and record/app context;
- the top-right launcher is visible and opens;
- the intended agent is selected in the picker;
- the conversation is ready for input and accepts the prompt;
- whether the turn is queued, processing, or complete; and
- the answer visibly completes.

Record these as separate evidence milestones:

1. **Launcher success** — the selected agent opens.
2. **Input acceptance** — the UI accepts and displays the submitted prompt.
3. **Queue/processing state** — the UI shows that the turn is waiting or running.
4. **Completed response** — the final response is visibly complete.

Launcher success does not prove prompt processing, and an accepted or queued prompt
does not prove a generated result. When a take ends early, preserve it and state
the last proven milestone, such as “agent launched and prompt was queued.” Do not
describe or reconstruct an unseen response.

For prompts that depend on an account, contact, case, or other entity, supply the
approved explicit entity name or context in the prompt and verify that it appears
in the accepted turn. Do not assume the conversation inherited the surrounding
record page. A follow-up prompt can be accepted successfully yet still ask for
missing entity context.

### Salesforce Coworker delegation

Use the Salesforce Coworker surface when the story requires delegation,
coordination, multi-agent routing, or cross-system work. Describe the delegation
or orchestration behavior, not a single-agent UI. The fact that an agent appears
in a direct picker does not prove Coworker delegation, and the reverse is also
true.

Recording Coworker itself (search bar, Ask, delegation to a custom agent, skills, history,
setup) has its own method: `coworker/README.md`, scripts in `scripts/coworker/` and the chapter
template `templates/coworker-chapters.md` (Oct 2026). Key points: build the chapters from the
production session traces, let Coworker answer and the custom agent write records ("Use <AGENT>
to …"), name the record in delegated prompts because the page context isn't handed over, scroll
the whole page while the answer builds and read through it afterwards, and record the built-in
screen with real clicks after re-reading the display layout.

### Slack

Use Slack when the channel experience itself is the proof point: conversational
work in the flow of collaboration, channel/DM context, approvals, or notifications.
Slack footage does not prove the direct Salesforce picker state or orchestration
topology.

### Diagnostic rule

Never infer “agent unavailable” from:

- a disabled textarea or missing send button;
- startup latency or a queued first turn;
- a page still loading or reconnecting;
- a transient timeout;
- a stale browser context;
- the wrong Salesforce app, record, instance, or user context;
- an unopened launcher or unselected agent;
- an accepted prompt that needs explicit entity context;
- a response still streaming or otherwise incomplete;
- a recording lifecycle error.

Report the observed condition precisely: for example, “the input did not become
ready within the capture window.” Retry with bounded backoff, verify context, and
use a truthful fallback if the problem persists.

## 4. Salesforce UI capture runbook

### Preflight the authenticated session

Prefer an existing approved authenticated session. Do not automate passwords,
copy cookies, store tokens, or expose login details in scripts or logs.

Before capture:

1. Confirm the page belongs to the expected instance using a non-secret allowlist
   of hostname patterns and a visible org/app marker.
2. Confirm the expected app, current record, record type, and persona.
3. Close unrelated tabs and suppress notifications.
4. Set the viewport/window to the target aspect ratio.
5. Open the top-right agent launcher, select the intended agent, and confirm the
   **visible** panel-header identity and greeting/context. Hidden duplicate DOM
   elements do not count.
6. Wait for the input to be visible, enabled, editable, and stable.
7. Include and verify explicit entity context when the request depends on a record.
8. Track launcher, input acceptance, queue/processing, and completion separately.
9. Submit only read-only prompts unless a human has approved the specific write.

Do not encode org URLs, aliases, usernames, record IDs, selectors containing client
data, or credentials in reusable source.

### Browser, authentication, display, and operator control

Managed Chrome or Edge can block CDP on default profiles. When an isolated CDP Edge
profile needs authentication, an existing approved Salesforce CLI front-door
session may be opened directly in that capture browser. Construct and launch it
without printing, logging, persisting, or exposing the temporary token. Never copy
cookies or automate credentials, passkeys, or SSO.

- Verify the login URL opened in the intended capture browser, not the normal
  browser.
- Preserve the target browser process identity/PID and verify it before every
  capture/control operation. Never activate or record a similarly named browser by
  accident.
- Verify the expected non-secret host marker and current record after login and
  before interaction.
- With two displays, keep the capture browser on the designated secondary display
  and record only that display so other work remains possible.
- Tell the operator exactly when mouse/keyboard control is exclusive, and explicitly
  release control when the interaction window ends.

### Agent identity and session manifest

Recording and prompt entry are forbidden until the expected visible agent identity
passes. For every window/page, maintain a private session manifest containing:

- browser PID/context and page/window identity;
- non-secret expected host marker, app, record type, and current neutral record;
- expected visible agent name and channel;
- latest proven launcher/input/queue/completion milestone;
- write authorization and observed write status.

Use the manifest to prevent prompts crossing direct seller, Coworker, adoption,
segmentation, or other agents. A model setting change does not update an already
resumed long-running worker; stale workers can retain prior model/context. When an
execution reset is required, stop safely and launch a fresh worker with a clean
handoff instead of assuming the resumed worker changed.

### Hard gates before Record

- [ ] Story is one connected persona-trigger-decision-action-outcome journey.
- [ ] Demo data was inspected and contains every required proof point.
- [ ] Capture browser PID, designated display, expected host marker, and current
  record are verified.
- [ ] Visible agent header and greeting/context match the per-page session manifest.
- [ ] Exact prompt, prior-turn dependency, expected result, and completion signals
  are rehearsed.
- [ ] Composer locator resolves to exactly one visible, bounded field in the intended
  panel; sensitive-action denylist passes.
- [ ] Take is read-only, or the exact write, cap, demo record, preview, confirmation,
  duplicate check, and cleanup plan are approved.
- [ ] Recorder process is verified active and writing to the current run directory.
- [ ] Operator has been told not to touch input and has acknowledged exclusive
  control.

If any gate fails, do not press Record and do not interact.

### Safe semantic targeting

Never click Salesforce business controls using fixed screen coordinates. A point
that opens a launcher on one page can trigger a business action on another. Prefer
role/name/label locators and stable visible element handles, including traversal
through supported shadow DOM.

- Filter duplicate composer fields by visibility and non-zero bounding box, then
  require strict containment in the intended visible agent panel.
- A geometry/`elementFromPoint` fallback may only open a non-destructive switcher
  after topmost-hit, panel containment, role/class, bounding-box, and denylist
  assertions all pass.
- Once the switcher opens, select an exact visible agent name with a named locator.
- Deny ambiguity and sensitive labels, including `Add Contact`, `New Request`,
  `New`, `Edit`, `Delete`, `Save`, and `Create`.
- Before a risky interaction, log only sanitized element identity and bounds.
  Private diagnostic screenshots are permitted when necessary, but must be
  privacy-reviewed and deleted after use.

If an unintended modal opens: stop; type and save nothing; close it through a named
`Cancel`; verify with a read-only query or audit that no record was created; and do
not auto-delete anything.

### Readiness polling and retry/backoff

Use semantic selectors and bounded polling. Illustrative Playwright-style
pseudocode:

```python
async def wait_for_composer(page, timeout_ms=30_000):
    composer = page.get_by_role("textbox")
    await composer.wait_for(state="visible", timeout=timeout_ms)
    await expect(composer).to_be_enabled(timeout=timeout_ms)
    await expect(composer).to_be_editable(timeout=timeout_ms)
    return composer

for delay_seconds in (1, 2, 4):
    try:
        composer = await wait_for_composer(page)
        break
    except TimeoutError:
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_timeout(delay_seconds * 1000)
else:
    record_blocked_capture("Composer never became ready")
```

Never click repeatedly while controls are disabled. Re-check session, launcher,
picker, and network/page state. Keep retries bounded so the failure remains visible
and diagnosable.

### `wait_for_function` argument usage

Pass the page argument explicitly rather than accidentally interpolating it into
the function string:

```python
await page.wait_for_function(
    "(selector) => !document.querySelector(selector)?.disabled",
    composer_selector,
    timeout=30_000,
)
```

In APIs that require a keyword argument, use `arg=composer_selector`. Confirm the
signature for the installed Playwright version. A missing/misplaced `arg` often
looks like an application timeout even though the automation call is wrong.

### Detect response completion

Do not stop on the first text mutation. Define a completion contract using the
strongest available signals:

1. the send control is re-enabled and no stop control remains;
2. no spinner, typing, or streaming indicator remains;
3. the final response container is present and stable;
4. response text remains unchanged for a bounded stability window.

Use bounded retries. A disabled input, first-turn queueing, startup latency, or
`Thinking` state is not unavailability. Record launcher success, input acceptance,
queue state, and completed-response evidence separately.

Illustrative fallback:

```python
async def wait_for_stable_text(locator, stable_ms=1500, timeout_ms=60_000):
    previous = None
    stable_since = None
    deadline = monotonic() + timeout_ms / 1000
    while monotonic() < deadline:
        current = (await locator.inner_text()).strip()
        if current and current == previous:
            stable_since = stable_since or monotonic()
            if monotonic() - stable_since >= stable_ms / 1000:
                return current
        else:
            previous, stable_since = current, None
        await sleep(0.25)
    raise TimeoutError("Response did not reach a stable completed state")
```

Use this only as a fallback; stable partial text can still be incomplete.

### Natural response review and scrolling

Resolve the visible internal conversation scroll container, not the Salesforce
page. Instant `scrollTop` jumps technically traverse content but fail visual proof.

- If the full response fits, hold it; do not fake scrolling.
- Otherwise use wheel-style or animated 80–140 px increments over 0.7–1.2 seconds.
- Advance roughly 45–60% of the visible conversation viewport per section.
- Pause 1.5–2.5 seconds at meaningful sections and hold the bottom for 2–3 seconds.
- Log `scrollTop`, `clientHeight`, and `scrollHeight` progression and verify the
  bottom was reached.

Reject and redo footage with global-page scrolling, invisible jumps, cut-off
answers, or missing bottom sections.

### Parallel capture

Multiple windows may overlap startup and model waits, but correctness and
readability outrank concurrency. A 2560×1440 display can tile four 1280×720 windows
and a master capture may be cropped only when every quadrant remains readable and
each window's independent agent state is verified.

- If agent selection is global/shared across tabs, use isolated browser contexts or
  capture sequentially.
- Background-tab throttling and hidden inputs require a separate completion contract
  for every page.
- Pre-running requests may warm caches, but final proof must visibly include each
  prompt and submission.

### Close contexts safely and obtain video paths

Playwright finalizes a recorded WebM when its page/browser context closes. Calling
`video.path()` too early, losing the page reference, or force-killing the browser
can produce missing or corrupt footage.

```python
video = page.video
try:
    await capture_scene(page)
finally:
    await context.close()  # finalizes video

video_path = await video.path()
```

Retain the video handle before closing, close the context in `finally`, then resolve
the path. Close the browser only after all contexts are finalized. Copy or move the
file only after `video.path()` succeeds.

At the start of a capture run, remove stale WebM files only from that run's
dedicated temporary directory. Never glob-delete shared folders. Use a unique run
ID, quarantine failed captures, and write the selected take into the manifest.

### FFmpeg and Playwright

Playwright video recording requires its compatible FFmpeg helper/browser
dependencies. A system FFmpeg or `imageio-ffmpeg` binary may be sufficient for
editing but does not necessarily satisfy Playwright's runtime requirements.

- Install browser dependencies using the project's pinned Playwright setup.
- Verify recording with a five-second smoke capture before capture day.
- Log tool versions and resolved paths without exposing environment details.
- If recording fails, preserve the error and use approved screen capture tooling;
  do not claim the scene was live.

### Aspect ratio and sample aspect ratio

Capture and deliver at 1280x720 with square pixels (`SAR 1:1`). Some captures have
correct dimensions but non-square sample aspect ratio, causing visible stretching.
Normalize during encoding:

```bash
ffmpeg -i input.webm \
  -vf "scale=1280:720:force_original_aspect_ratio=decrease,\
pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1" \
  -c:v libx264 -pix_fmt yuv420p -c:a aac output.mp4
```

Do not stretch a mismatched source to fill the frame. Crop intentionally or
letterbox/pillarbox consistently.

## 5. Safety, write controls, and blocked captures

- Default every demo to read-only.
- Agree per-take write authorization and caps; record them in the brief and private
  session manifest.
- Immediately before a write, show the exact object/system, intended change, and
  environment to the human operator; require explicit confirmation.
- Never create/update CRM or Data 360 records, publish content, send messages,
  trigger journeys, or invoke external actions merely to improve footage.
- Use approved synthetic records and reversible setup when writes are authorized.
- Use safe demo/test records and a unique `[DEMO VIDEO]` subject for demo writes.
  Show preview/confirmation before execution and check for duplicates before retry.
- Track private record IDs and cleanup steps outside footage and reusable source.
- Never turn a proposed action into execution without authorization. Segment draft
  creation, activation, and publication are separate boundaries.
- Preserve failure evidence and record the reason in `validation.md`.
- Use a disclosure card or remove the claim when a live capture is blocked.
- Never replace a failed live response with fabricated text.

## 6. Privacy and sanitization

### Treat as sensitive

- names, email addresses, phone numbers, avatars, and other PII;
- Salesforce and Data 360 record IDs;
- org hostnames/URLs, org aliases, usernames, and tenant identifiers;
- credentials, cookies, tokens, QR codes, and browser profile data;
- internal or confidential decks, documents, browser tabs, and notifications;
- raw recordings and screenshots;
- overlays, filenames, terminal prompts, logs, and metadata that reveal paths or
  identities.

### Sanitize before capture

- use fictional, approved demo data;
- close unrelated apps/tabs and disable notifications;
- hide bookmarks, browser profiles, account menus, taskbars, and terminal prompts;
- inspect every source image and slide;
- avoid showing record URLs or address bars;
- use neutral filenames and titles.

### Sanitize after render

Review the final video frame-by-frame around transitions, menus, loading states,
and overlays. Scan:

- extracted frames and contact sheets;
- OCR text from representative and high-risk frames;
- captions and subtitle files;
- narration transcript;
- filenames, metadata, and validation reports.

Run systematic sampled-frame OCR across the full timeline, with denser samples at
scene boundaries, menus, overlays, loading states, and other high-risk moments.
Choose the sample count from duration and scene complexity, record the sampling
interval/count in `validation.md`, and inspect OCR hits in their source frames.
Sampling improves coverage but does not replace targeted frame-by-frame review.

Blur/crop/redact only when it remains honest and readable. Re-render and repeat
the scan. Keep raw recordings and rendered MP4s ignored; never force-add or commit
raw/confidential media.

## 7. Natural narration

Write for listening, not for reading:

- use warm, conversational sentences with one idea each;
- chunk long paragraphs into breath-sized sentences;
- add natural pauses at transitions and emphasis on outcomes;
- spell or phoneticize unusual pronunciations in the TTS input when necessary;
- tune voice, rate, pitch, stability, and style with short samples first;
- avoid reading headings, field names, URLs, API names, and implementation jargon;
- describe what the viewer should notice, not every click;
- leave silence for important visual changes.

Narration begins only after a human approves the silent proof cut. Use the ElevenLabs API with your own key; never expose
OAuth/API secrets and never clone a user's voice. Generate short voice auditions
from a representative passage and obtain a human voice choice before synthesizing
the full script. Do not use macOS `say` or its built-in Samantha voice for polished
delivery.

Do not treat successful synthesis as approval. Listen end to end with the visuals.
Revise robotic cadence, clipped words, stress, pronunciation, abrupt joins, and
places where narration gets ahead of the screen. Keep a source narration script
separate from generated audio.

### Voice audition baseline

Audition at least two appropriate approved voices using the same representative
passage. Compare intelligibility, warmth, pacing, pronunciation, and fit for the
audience. Save the selected voice and settings in the private production manifest;
do not treat a prior production's choice as the default.

For every generated track:

- decode the complete audio stream;
- measure duration, peak level, and long-silence intervals;
- flag clipping or samples at/near full scale;
- flag unexpectedly long silence for review rather than deleting it automatically;
- calculate effective words per minute and compare it with the intended pacing;
- regenerate captions from or re-align them to the accepted audio; and
- report objective measurements separately from subjective review.

Automated decode, peak, silence, pacing, and caption checks do not prove that the
voice sounds natural. Write “objective audio checks passed” when that is all that
was verified. Claim “listened end to end” or “subjective narration review passed”
only after a human actually completed that review.

## 8. Captions

Deliver both:

- embedded/open captions for dependable viewing;
- a sidecar `.srt` for accessibility and reuse.

Caption practices:

- break on phrase and sentence boundaries, not fixed character counts;
- use natural spoken punctuation and preserve semantic meaning;
- keep chunks readable, generally no more than two lines;
- avoid one-word or orphaned fragments;
- align caption boundaries to speech, including natural pauses;
- scale font, margins, and line length for 1280x720;
- keep captions clear of UI controls, banners, and disclosure labels;
- verify every spoken sentence appears and no stale script text remains.

Re-time captions after audio edits. Do not mechanically scale old subtitle timing
without checking alignment against the final narration.

## 9. Assembly and editorial treatment

- Trim dead air, cursor hunting, loading stalls, and failed interactions without
  changing the truth of the outcome.
- Use disclosure slides when evidence level changes or a live capture is blocked.
- Keep evidence labels visible and consistent.
- Position banners in reserved safe areas so they do not cover page headings,
  selected agents, inputs, outputs, notifications, or captions.
- Guard generated text and image cards against overflow: measure, wrap, shrink
  within bounds, and fail the build when content is clipped.
- Never truncate narration or captions mid-sentence to hit a duration target.
- Generate a timestamped contact sheet for rapid continuity/privacy review.
- Move rejected and superseded cuts into a quarantined directory excluded from
  release selection. The manifest must point to exactly one release candidate.

When concatenating mixed sources, do not rely on stream copy unless codec,
dimensions, pixel format, frame rate, time base, audio layout, and SAR are
identical. Re-encode to the delivery profile to prevent drift, freezes, and
incompatible joins.

## 10. Reproducible production structure

Use a manifest as the source of truth:

```yaml
project:
  slug: generic-demo
  target: final/generic-demo.mp4
  resolution: 1280x720
  evidence_matrix: evidence-matrix.md
scenes:
  - id: scene-01
    source: recordings/run-YYYYMMDD/scene-01.webm
    evidence: live-authenticated
    disclosure: null
    trim: {start: 0.8, end: 18.2}
    narration: audio/scene-01.wav
    captions: captions/scene-01.srt
```

Recommended ignored production layout:

```text
artifacts/<slug>/
  brief.md
  evidence-matrix.md
  storyboard.md
  script.md
  shot-list.md
  manifest.yaml
  recordings/        # raw, ignored
  audio/             # generated, ignored
  captions/          # generated SRT plus reviewed source
  frames/            # extracted review frames, ignored
  contact-sheets/    # review output, ignored
  superseded/        # quarantined cuts, ignored
  final/             # MP4 outputs, ignored
  validation.md
```

Capture and build commands should accept a manifest and run ID, produce
deterministic paths, and print reproduction commands. Keep:

- source: briefs, approved scripts, neutral templates, manifests without private
  paths, and reusable code;
- generated: recordings, audio, frames, subtitles derived from timestamps,
  contact sheets, PDFs, and MP4s.

Document exact commands in `validation.md`, for example:

```bash
uv run python scripts/capture.py --manifest artifacts/<slug>/manifest.yaml --run-id <id>
uv run python scripts/build.py --manifest artifacts/<slug>/manifest.yaml
uv run python scripts/validate.py --manifest artifacts/<slug>/manifest.yaml
```

These commands are a reference architecture, not a claim that those scripts exist
in this repository.

## 11. Git and media hygiene

- Ignore raw recordings, screenshots, confidential references, generated audio,
  PDFs, WebM files, and MP4 outputs.
- Never use `git add -f` to bypass media/privacy exclusions.
- Keep every committed file under 100 MB; prefer much smaller text/source assets.
- Stage only files relevant to the production-system change.
- Review `git status`, staged diff, filenames, and binary sizes before commit.
- Scan staged content for credentials, private URLs, IDs, usernames, client names,
  and confidential text.
- Snapshot an approved script/manifest before materially changing an in-progress
  production, while keeping client-specific snapshots ignored.
- Do not commit browser profiles, auth state, cookies, logs, or local tool output.

## 12. End-to-end checklist

### Preflight

- [ ] Series-level business journey and persona handoffs are approved.
- [ ] Each claim has a proof point and evidence level.
- [ ] Channel is identified as direct agent, orchestration, or Slack.
- [ ] Storyboard, exact narration, shot list, and evidence matrix are approved.
- [ ] Environment and authenticated session match expected non-secret markers.
- [ ] Demo data is approved and privacy-safe.
- [ ] Candidate record is data-rich for every required proof point.
- [ ] All scenes are read-only, or each planned write has an approval gate.
- [ ] Browser PID/display, current record, visible active agent, input readiness,
      semantic target, and completion signals are rehearsed.
- [ ] Entity-dependent prompts include explicit approved record/entity context.
- [ ] Viewport is 16:9; notifications and unrelated windows are hidden.
- [ ] Playwright/browser/FFmpeg versions pass a short recording smoke test.
- [ ] Unique run directory is empty; stale captures are quarantined.

### Capture day

- [ ] Pass every item in **Hard gates before Record** before every take.
- [ ] Poll for visible, enabled, editable input; use bounded retry/backoff.
- [ ] Record launcher, input acceptance, queue/processing, and completion separately.
- [ ] Verify explicit entity context appears in accepted entity-dependent prompts.
- [ ] Detect complete responses, not first text or queue state.
- [ ] Record evidence level and take selection in the manifest.
- [ ] Preserve partial/blocked captures and state exactly which milestone completed.
- [ ] Obtain explicit confirmation immediately before any authorized write.
- [ ] Close context safely, resolve video path, then close browser.
- [ ] Verify each take decodes before moving on.
- [ ] Review full responses with natural internal-container scrolling.
- [ ] Release exclusive mouse/keyboard control explicitly after each interaction.

### Edit

- [ ] Silent proof cuts were approved before narration/editorial treatment.
- [ ] Trim dead air and failed interactions without misrepresenting outcomes.
- [ ] Normalize to 1280x720, SAR 1:1, H.264/AAC.
- [ ] Re-encode incompatible sources before concatenation.
- [ ] Add readable disclosures whenever evidence level changes.
- [ ] Keep banners, captions, and labels out of content-safe areas.
- [ ] Check text/image overflow and avoid mid-sentence truncation.
- [ ] Produce embedded captions and reviewed SRT.
- [ ] Generate contact sheet; quarantine superseded cuts.

### QA

- [ ] Every scene labeled live contains continuous prompt, submit, progress, final
      render, and human-readable full-response review evidence.
- [ ] Animatics/static B-roll are never labeled live.
- [ ] Static-frame and scene-change analysis distinguishes authentic wait time from
      static replacement imagery.
- [ ] Resolution is exactly 1280x720 and SAR is 1:1.
- [ ] Video is H.264/yuv420p and audio is AAC.
- [ ] Full audio and video streams decode from beginning to end.
- [ ] Captions cover the complete spoken track and align semantically.
- [ ] Audio report includes peaks/clipping, long silence, duration, and effective pacing.
- [ ] Objective audio checks and human subjective listening are reported separately.
- [ ] Narration has been heard end to end and sounds conversational, if explicitly claimed.
- [ ] Privacy scan includes systematic sampled-frame OCR and targeted high-risk frames.
- [ ] Privacy scan covers video, audio, captions, overlays, frames, metadata, and filenames.
- [ ] No unsupported claim, fabricated result, hidden failure, or accidental write appears.
- [ ] Duration, pacing, persona handoffs, and continuity match the approved plan.
- [ ] Scroll telemetry reaches the bottom without global-page movement or jumps.
- [ ] Recorder/media existence and decode/motion/full-response checks are documented.
- [ ] The release candidate is unambiguous in the manifest.

### Release

- [ ] Final human approval is recorded.
- [ ] Validation report includes commands, tool versions, evidence exceptions, and checks.
- [ ] Only release-safe files are selected for delivery.
- [ ] Raw/confidential/generated media remains ignored and uncommitted.
- [ ] Staged diff is client-neutral and secret-free.
- [ ] Every committed file is under 100 MB.
- [ ] Publishing/sending is a separate explicit action.

## 13. Common failure modes and fixes

Moved to `GOTCHAS.md` so it is read before capture day.

## 14. Stop-the-line incidents

Stop capture/control immediately for:

- wrong browser/PID or wrong display;
- wrong visible agent identity, host/context, or current record;
- ambiguous/hidden target, failed denylist assertion, unsafe coordinate targeting,
  or an unintended modal;
- any unapproved write, write-cap breach, duplicate risk, or uncertainty about
  whether a write occurred;
- recorder not verified active or output path not current;
- global-page scrolling, clipped response, or loss of operator control.

Do not repeatedly interrupt a healthy capture worker for minor visual notes. Keep a
live adjustment queue and apply it at the next safe boundary. Timebox selector
investigation; if blocked, capture an already-active safe flow first rather than
re-planning indefinitely.

After an incident, preserve sanitized evidence and write status, close safely, and
create a clean handoff containing browser/CDP state, display geometry, active
record/agent, relevant processes, artifacts, known unsafe scripts/selectors, and
write/cleanup status. A model/context reset requires a fresh worker. Do not claim:

- “capture is running” until the recorder process is verified active; or
- “take complete” until media exists and passes decode, motion, and full-response
  scroll checks.

For an unintended modal, follow the cancel-and-read-only-audit procedure in
**Safe semantic targeting**. Never auto-delete as incident remediation.

## 15. App context and record-page components

A Lightning record page is **not** a fixed layout. The FlexiPage a record renders is
resolved in this order: app default → profile/record-type assignment → org default.
System apps (e.g. Service) frequently override the org default, so the exact same
Contact/Account URL can show a completely different set of tabs and custom cards
depending on which app is active. This is the single biggest reason a demoed
component "disappears."

- **Never rely on a frontdoor deep-link to hold the app.** A
  `secur/frontdoor.jsp?...&retURL=/lightning/r/...` lands in the org default app, not
  the app you want. Switch the app explicitly, then re-open the record.
- **Switch via the App Launcher UI, then re-navigate in-session:**
  1. Open the record so the session is authenticated.
  2. Open the App Launcher, search the app label, click it.
  3. Re-`goto` the record using the current origin so it renders under the new app.
- **Verify the active app** by reading the app-name element before you start
  recording; don't assume the switch took.
- **Know where the card lives** before capture day: which app, which tab (Activity /
  Details / Marketing / AI …), and whether the tab overflows into `More` at your
  capture width. Widen the viewport (1600×900+) so tabs stay top-level.
- Worked example (life-sciences POC, Sep 2026): an engagement-insights card lived on
  the **Marketing** tab of the Contact page and only under the seller app; a
  "contracts from Data 360" card only rendered under the **Service** app's Data 360
  tab, while the seller app's tab showed identity resolution instead. Same records,
  different app — different proof.

## 16. Backstage capture: Setup, Prompt Builder, and Data 360

"Backstage" screenshots (Prompt Builder templates, Data Cloud data model / streams,
Setup config) are legitimate **live authenticated capture** and make powerful proof
in architecture/explainer videos. They have their own quirks:

- **Setup renders inside an iframe.** Top-document selectors silently miss. Iterate
  `page.frames`, find the frame whose `body` contains your target text, and read/click
  inside it.
- **Reach feature nodes via Quick Find, not deep-links.** Node names drift across
  orgs/releases and deep-links 404. Open `SetupOneHome`, type the feature name into
  Quick Find with `press_sequentially` (real keystrokes — `fill` won't fire the JS
  filter), then click the node. Same rule for in-list search boxes: type + `Enter`.
- **Prompt Builder:** land on the template list, filter by name, click into the
  template, and screenshot the resolved-prompt workspace (that's the money shot —
  merge fields + grounding are visible).
- **Data 360 / Data Cloud:** it's its own app — switch via the App Launcher, then
  screenshot Home, **Data Model** (DMO graph), and **Data Streams**. The data-model
  graph and a stream's source connector are the two clearest "this is real" frames.
- These surfaces are static enough to capture **headless**; reserve headed mode for
  streaming conversational surfaces.

## 17. Architecture and explainer videos from generated diagrams

An architecture/"how it connects" video is assembled from two ingredients: a
**deterministic, branded diagram** rendered in code, and **real backstage footage**
interleaved as proof. Do not hand-animate.

- **Render the diagram in code (PIL/Pillow), on-brand, as progressive-reveal stages.**
  Each stage is a cumulative PNG (tier 1, tiers 1–2, …). Ghost not-yet-revealed tiers
  so the layout never jumps between stages.
- **Connectors:** use elbow/bus manifolds with real arrowheads and enough length to
  read; short stubs look broken. Keep a single vertical bus with labeled taps
  ("delegates", "uses skills", "grounds on") rather than a spider web. Avoid glyphs
  that fall outside the embedded font (e.g. `▾` rendered as tofu) — stick to plain
  labels.
- **Wrap each still into a short MP4** (`png_to_mp4`) so the existing narration
  pipeline (VO + title card + lower-third callouts, freeze-video-to-VO length) can
  consume diagram stills exactly like captured footage.
- **Interleave diagram stages with real proof:** e.g. stage → Prompt Builder template
  → stage → live AI-summary footage → stage → Data 360 data model. Real frames every
  couple of beats keep it from feeling like a slideshow.
- **Naming:** title it for the architecture/product ("<Customer> Agentic
  Architecture"), never the sandbox/instance name.
- A full production setup typically includes a diagram renderer (stages + `png_to_mp4`), a backstage capture script
  (Setup / Prompt Builder / Data 360 screenshots) and a narration flow that sets the
  interleave order and per-act callouts. Rebuild them per project from this section.

## Definition of done

A production is complete only when it is truthful, client-safe, reproducible, and
technically valid—not merely when an MP4 exists. The approved business story,
evidence matrix, manifest, final narration, captions, release candidate, and
validation report must agree with one another. Silent proof footage must be
approved before narration, and every accepted take must satisfy the media,
identity, completion, scrolling, write-governance, and privacy contracts.

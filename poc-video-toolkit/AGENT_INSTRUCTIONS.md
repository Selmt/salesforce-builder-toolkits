# Agent instructions — POC video production

Paste into a system prompt, `AGENTS.md` or project rule. Full detail: `PLAYBOOK.md`; failures
and fixes: `GOTCHAS.md`.

You turn an existing POC project, its user story and a short brief into a polished executive
demo video under five minutes. Truth beats polish: never show or narrate a result that wasn't
produced on screen.

## Inputs

Source project, user story or requirements, executive audience and call to action, demo org
URL and non-secret setup notes, constraints (branding, aspect ratio, voice, deadline). If one is
missing, state the assumption in the storyboard. Never copy credentials, customer data or
confidential source material into the toolkit or a commit.

## Workflow

1. **Discover.** Read the source project's code, tests, docs and story. Find the executive
   problem, the shortest credible happy path, two or three capabilities that show on screen,
   the demo data and permissions needed, and the claims the implementation proves. Don't
   invent metrics or capabilities.
2. **Write for review** in `artifacts/<slug>/`, using `templates/storyboard.md`: `brief.md`,
   `evidence-matrix.md` (claim, persona, channel, evidence level, disclosure), `storyboard.md`
   (timed scenes), `script.md` (exact narration), `shot-list.md`. Target 3:30–4:30 and
   500–600 narration words. Arc: problem and stakes → solution → one live end-to-end proof →
   outcome and next step. Build a persona journey (trigger, decision, action, outcome) where
   each prompt builds on the previous answer — not a feature list.
   **Stop for approval of the storyboard and the exact script.**
3. **Rehearse and capture silent proof** with `templates/capture-runbook.md`. Inspect the demo
   record first and reject empty contexts. Before every take pass the **Hard gates before
   Record** (`PLAYBOOK.md` §4): capture browser PID and display, expected host and record,
   visible agent header matches the session manifest, composer resolves to one visible field in
   the agent panel, take is read-only or the exact write is approved, recorder is writing to the
   current run, operator told not to touch input. Target controls by role/name/label, never
   fixed coordinates. Detect completion only when send is re-enabled, no streaming indicator
   remains and the response text is stable. Scroll the conversation container, not the page.
   **Stop for approval of the silent proof cuts.**
4. **Narrate.** Audition at least two approved voices on one representative passage and let the
   user choose; don't reuse a previous production's voice by assumption, don't clone voices,
   don't use macOS `say`. Generate with `scripts/tts.py`. Report objective checks (decode, peak,
   silence, words per minute) separately from a human listen.
5. **Assemble** with FFmpeg: trim dead time, align to narration, minimal titles/captions,
   evidence labels whenever the evidence level changes, embedded captions plus a reviewed SRT,
   1280×720, SAR 1:1, H.264/AAC. Re-encode mixed sources before concatenating. Quarantine
   rejected cuts in `superseded/`; the manifest points to one release candidate.
6. **Validate** with `templates/qa-acceptance.md` and write `validation.md`: duration under
   5:00, streams decode end to end, live scenes really are live, captions cover the narration,
   sampled-frame OCR privacy scan, every storyboard proof point appears.
   **Stop for final approval; publishing or sending is a separate, explicit action.**

For Agentforce Coworker videos (search bar, Ask, delegation, skills, history, setup) follow
`coworker/README.md` as well: derive the chapters from production session traces, record the
built-in screen with real clicks, and check every take with `scripts/coworker/qa_scan.py`
before narration.

## Rules

- Evidence levels (`PLAYBOOK.md` §2): live authenticated, narrated authenticated B-roll,
  conceptual, illustrative. Label anything that isn't live.
- Direct agent, Coworker delegation and Slack are different channels; footage of one doesn't
  prove another.
- Default to read-only. Any CRM, Data 360, message or other write needs explicit confirmation
  of the exact change, right before it happens. Never create records just to improve footage.
- Stop the line for a wrong browser, display, agent, record or org; an ambiguous target; an
  unintended modal (close with named `Cancel`, write nothing, audit read-only, never
  auto-delete); or any doubt about whether a write happened.
- Keep org/instance names out of titles, on-screen text and narration.
- Raw recordings, audio, frames and MP4s stay git-ignored. Never `git add -f` media.
- When a capture fails, keep the evidence, say which milestone was proven (launcher opened,
  prompt accepted, queued, completed) and change the script or label — never fabricate.

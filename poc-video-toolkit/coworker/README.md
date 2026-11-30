# Recording Agentforce Coworker videos

Field-tested method for training and demo videos of Agentforce Coworker (the agent behind the
Salesforce search bar and **Ask**), including hand-offs to custom employee agents and skills.
Learned while producing an 11-chapter rep training series in a customer sandbox, 28–29 October
2026. Read `../GOTCHAS.md` (Coworker rows dated 28 Oct 2026) before the first take.

Scripts: `../scripts/coworker/` (driver, take runner, QA scan, edit, narration, production-flow
analysis). Template: `../templates/coworker-chapters.md`.

## 1. Build the story from production, not from features

Training videos convince when they replay what users already do. Before writing a single prompt:

1. Pull the session traces of the agent users have today (Agentforce Session Tracing in Data 360:
   `ssot__AiAgentSession__dlm`, `ssot__AiAgentInteraction__dlm`,
   `ssot__AiAgentInteractionMessage__dlm`, `ssot__AiAgentInteractionStep__dlm`). Read-only SQL
   through `/ssot/query-sql`; never deploy helper Apex into production for this.
   `scripts/coworker/stdm_flows.py` does the pull and the analysis.
2. Reconstruct each session as its sequence of **action steps** (overview → instruments → log
   visit …), not just messages. Count the flows, the most common next step after each action,
   and the rep-day patterns across sessions.
3. Read real user phrasings per flow (first message, follow-ups, one-word replies such as "1",
   "yes"). Use them nearly verbatim in the prompts.
4. Keep the raw export outside the repository (`/tmp`) and quote nothing customer-specific in
   committed files.

What this showed in the reference production (sales reps with a custom employee agent):

| Finding | Consequence for the videos |
|---|---|
| Conversations do one job; visit logging was the largest single flow | One video per job; logging gets its own chapter |
| After an overview, reps asked for contact overview, logging, instruments, past visits | Those are the follow-ups in the "prepare" chapter |
| Contact lists were almost never a goal on their own | Don't build a story around them |
| Prepare in the morning, log about an hour later, batch-log at the end of the day | Chapters follow the rep's day |
| Reps type the same prep chain every day | That chain becomes the skill in the skills chapter |

Write the chapters as a day in the life (prepare → meet → log → tidy up → batch log → quick
checks → who does what → skills → history → setup). Each chapter is its own short video and
the series tells one story. Get the chapter plan approved before recording
(`templates/coworker-chapters.md`).

## 2. Coworker and a custom agent: who does what

- Coworker answers questions itself (search, summaries, overviews, "what happened this week").
- Record creation and domain-specific actions belong to the custom agent. Ask for it by name:
  "Use <AGENT> to …". Coworker shows **Delegating to <AGENT>** / **Agent Delegation**, then
  **Heard back from <AGENT>** with the agent's answer.
- Coworker's own record creation (Agent Actions switched on) works but skips custom fields the
  custom agent knows (in the reference org: event topics, outcome type, customer reaction) and
  showed visible retries ("Tool encountered an error"). Show the custom agent for writes.
- The hand-off does **not** carry the record page context: the custom agent asks again which
  account. Name the account in the prompt; expect a disambiguation question anyway.
- The custom agent confirms by text ("say yes to confirm"); Coworker's own proposals use a
  **Confirm / Cancel** card. Script both.
- A hand-off plus answer took up to about 90 seconds (Coworker's delegation timeout). Plan the
  narration over the wait, or speed it up with a visible label.
- Verify what the custom agent saved: in the reference org it showed the right time in the chat
  but stored the event in the wrong time zone. Don't zoom in on saved fields you haven't checked.

## 3. Coworker UI facts that matter for capture

| Element | Behaviour (Oct 2026) |
|---|---|
| Header **Ask** button | Opens the Coworker page in a new console tab ("Ask: …"); a question typed in the search panel first is dropped |
| Composer | `contenteditable` div; type after clicking it |
| Send | Button labelled **Send**, disabled until there is text; Return did not send in a take |
| Record context | "this account" works when Ask is clicked on the record page (Coworker's own answers) |
| Scrolling | The whole Lightning page scrolls (`document.scrollingElement`), not an inner chat panel |
| Left panel | New chat, Skills, Recents (history); Recents reopens a chat with full context |
| Start page | Find, Catch Up, Plan menus under the composer |
| Skills → New | Starts a chat ("create a new skill") — describe name, when to use, steps; Coworker proposes the skill card with Confirm |
| Running a skill | "Run <skill> for <record>" shows **Using skill**. Every Coworker user can create and run skills (bundled in `AISearchUser`); AI Skill Manager only to manage other users' skills (2026-11-02; `../../coworker-toolkit/SKILLS.md`) |
| Feedback icons | Thumbs under each answer open a feedback modal on a stray click — keep the cursor off them |
| Setup | Setup → Quick Find "Agentforce Coworker" → Get Started (Salesforce Go page on the `salesforce-setup.com` host) |

## 4. Capture method that worked

Browser: isolated Edge with CDP (`../scripts/start-edge-cdp.sh`), logged in with the CLI
front-door URL (never print the token). Display: the user's laptop screen.

1. **Place the window every time.** Read the display layout right before each take
   (`CGDisplayIsBuiltin`), set the window bounds through CDP (`Browser.setWindowBounds`), assert
   `screenX/screenY/outerWidth/outerHeight` lie inside the built-in display, and record the
   display whose pixel size matches it. Layouts change mid-session (an external monitor became
   main and moved the laptop to negative coordinates).
2. **Real clicks.** Locate elements through the DOM (deep search through shadow roots), convert to
   screen coordinates (`screenX + (outerWidth-innerWidth)/2 + rect.x`,
   `screenY + (outerHeight-innerHeight) + rect.y`), move and click with `cliclick` using the
   absolute form `m:=x,=y`, then read back `cliclick p`. Viewers see the cursor; `screencapture -k`
   shows the clicks.
3. **Visible typing.** Playwright `keyboard.type(text, delay=35)` after a real click in the
   composer.
4. **Send and verify.** Wait until Send is enabled, click, confirm the composer emptied; retry
   once.
5. **Busy detection.** Not done while a Stop button exists or the last lines show "Thinking",
   "Taking another look" or "Trying a different angle"; done after about 15 s with no change in
   page height and text length.
6. **Tell the story while it works.** During the answer, scroll the page to the bottom every
   2 s so viewers watch Coworker search and build the answer. When it's done, scroll back to the
   user's message and read down at about 110 px per 0.85 s to the end, re-measuring the bottom as
   it grows.
7. **Multi-turn.** Every follow-up builds on the previous answer in the same chat; start a new
   chat only when the story does.
8. **Delegated turns.** After each agent reply, answer clarifying questions with scripted rules
   (which account → "the first one, <account> in <city>"), detect the proposal ("say yes to
   confirm", "look good?") and only then send "Yes" or click Confirm.
9. **Start clean.** Navigate to the start page in-session, close old "Ask:" tabs, close system
   banners with their own close link (`div.slds-notify_alert.system-message` → `a.close-btn`;
   a generic "close" button match opened another tab once).
10. **Record** with `screencapture -v -k -x -D <n> -V <seconds> <absolute path>`; trim the idle tail
    later. Keep `caffeinate` running. Tell the user the mouse and keyboard are yours for the take
    — a phone call with Chrome in front caused a stray click and a feedback modal.
11. **Writes.** Agree the exact records up front, take a baseline count of records the user
    created today, confirm only in the final take, and clean up afterwards with a query. Some orgs
    block task deletion with a validation rule; set the status to Cancelled instead.
12. **Setup walkthrough.** Read-only: scroll section by section (`scrollIntoView` with
    `block:'start'` so banners above stay off screen) and hover each heading; never click toggles,
    "Try Again" or "Manage". Pre-scroll before the recorder starts so error banners never appear.

Keep the working directory in the git-ignored production folder, not `/tmp` — macOS cleared
`/tmp` overnight and took the scripts' working state with it.

## 5. Check every take before narration

`scripts/coworker/qa_scan.py`:

- Extract a frame every 5 s, OCR with `tesseract` through `xargs -P 6` (`OMP_THREAD_LIMIT=1`).
- Search for: tool errors, feedback modal text, system banners, setup error banners, raw record
  IDs, sandbox or org names, wrong tabs.
- Change score on the content area only (exclude the menu bar clock) to find where the action
  ends and where long still stretches are.
- A colour scan for red error banners catches what OCR misses.

In the reference production this found: the sandbox name in the app header and the org URL in
every take, a raw ID in the address bar, an old system banner, and a setup error banner for the
first 3 seconds of the setup take.

## 6. Edit

`scripts/coworker/edit_cuts.py`:

- Crop the browser chrome (menu bar, tabs, address bar) and cover the sandbox name pill with a
  solid fill matching the header (blur leaves a smudge). Normalise takes whose layout is shifted
  by a banner with a different crop offset.
- Speed up still stretches of 15 s or more (×6) with an on-screen "Sped up ×6" label; cut the
  idle tail.
- 1280×720, SAR 1:1, 30 fps, H.264.
- Join two takes for one chapter when the story continued in the same chat.
- Quarantine superseded takes in `raw/superseded/`.

## 7. Narrate and caption

`scripts/coworker/narrate_beats.py`:

- Audition at least two voices from the requested accent and gender on one passage; keep both
  files. British female voices that worked: ElevenLabs Alice (`Xb7hH8MSUJpSbSDYk0k2`) and Lily
  (`pFZP5JQG7iQjIQuC4Bku`) through `../scripts/tts.py`.
- Write narration as **beats**, one short paragraph per screen moment. Place each beat at the
  time its anchor text first appears in the cut's OCR (one frame every 2 s), never before the
  previous beat ends; keep the computed times in the beats file so a re-render doesn't need OCR.
  Anchors must be unique to the answer (the tab "Opportunities & Tenders" matched "Opportunities").
- Generate one clip per beat, mix with `adelay`; captions from the same beats (two lines, about
  80 characters each), burned in plus an SRT file. Chapter title top-left for 5 s.
- Check every sentence against the screen text before it ships; reword what the screen doesn't
  show.
- The Homebrew FFmpeg lacked `drawtext` and `subtitles`; the `imageio-ffmpeg` binary has both.

## 8. Slides from the official deck

Use the Google Workspace MCP: `get_presentation` lists slide IDs and text;
`get_page_thumbnail` with `LARGE` returns a 1600×900 PNG URL to download. Use customer-facing
slides only (skip internal instruction, pricing and roadmap slides). Each slide stays on screen
for its narration beat plus about 1 s, with 0.4 s fades, before the screen recording starts. If
the MCP reports 401 after you are signed in, call its `mcp_auth` to reconnect.

## 9. Command-line preview doesn't replace the UI

`sf agent preview start --api-name SearchAgent` failed with "Invalid user ID provided on start
session" (no agent user on the org's agents), and the Search Agent has no Agent Script file to
preview locally. Test and record Coworker in the browser.

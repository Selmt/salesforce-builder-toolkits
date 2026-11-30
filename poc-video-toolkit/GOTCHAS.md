# Gotchas — POC video production

Every failure met so far, with the cause and the fix. Dates come from when the lesson was
recorded in the source project (POC video productions for Agentforce and Data 360 POCs,
Aug–Oct 2026).

## Agent capture (Sep 2026)

| Failure | Likely cause | Concrete fix |
| --- | --- | --- |
| Playwright timeout | Wrong context, selector, session, or page still loading | Verify expected instance/app, use semantic selectors, poll readiness, bounded reload/backoff, and report blocked capture |
| Textarea is disabled | Agent/picker not ready, reconnecting, or response still active | Re-open launcher, verify selected agent, wait for enabled/editable state; do not infer agent absence |
| First prompt remains queued | Agent launched but first turn has not completed | Record launcher/input/queue milestones separately, wait with a bound, and never claim a generated result |
| Follow-up asks for an entity | Ambient record context was not inherited | Include an approved explicit entity name/context in the prompt and verify it in the accepted turn |
| `wait_for_function` fails immediately | Argument passed in wrong position or API signature mismatch | Pass selector as the function argument (`arg=` where required) and check installed-version docs |
| Streaming agent answer hangs on "Thinking" | Headless Chrome mis-renders Einstein Copilot's streaming buffer | Capture the Ask/Coworker surface in **headed** mode; keep headless for record-page and backstage screenshots |
| Agent action times out on Data Cloud reads | Slow DMO/DLO queries behind an invocable | Add a Platform Cache-aside around the service (cache the resolved prompt/payload); pick a demo record with lighter data if latency persists |

## Agent capture (Oct 2026)

| Failure | Likely cause | Concrete fix |
| --- | --- | --- |
| Agent answers with unrelated content or a generic error although the header shows the right agent | A programmatic `open(agentId)` + `execute()` raced the panel switch and the utterance went to the last-used agent | For capture, use launcher → picker → verified header → typed prompt; confirm in the session traces which agent/planner actually answered before using the take |
| Typed question appears in the wrong text box | "First visible textarea" matched a page editor instead of the embedded agent's composer | Scope composer lookups to the agent's frame/panel; never use a page-wide first-match for input |
| AI output mentions "duplicate cases" or odd history | Earlier rehearsal records on the same demo asset leak into retrieval and history context | Use a fresh fictional record per take for write flows and delete rehearsal records (and their child records) before the final takes |

## Salesforce UI (Sep 2026)

| Failure | Likely cause | Concrete fix |
| --- | --- | --- |
| Record component/card missing on the page | Same record renders a different FlexiPage per Lightning **app** (app default overrides org default) | Switch app via the **App Launcher UI** (not a frontdoor deep-link, which resets to the default app), then re-open the record **in-session**; verify the expected app label is showing |
| A tab/button is not found | Tab overflowed into the **More** menu at a narrow viewport | Widen the capture viewport (e.g. 1600×900) or click `More` then the tab; try direct label first, then via overflow |
| Setup/backstage list looks empty to selectors | Setup content renders inside an **iframe**; top-document text/click miss it | Iterate `page.frames`, read `frame.locator("body").inner_text()`, and click within the frame that contains the target |
| Setup node deep-link 404s (`ClientHash is not defined` / Page not found) | Setup node name differs by org/release | Reach it via **Setup Quick Find**: open `SetupOneHome`, `press_sequentially` the feature name (real keystrokes — `fill` won't trigger the JS filter), then click the revealed node |
| In-list search box doesn't filter | `fill()` set the value without firing input/keydown | Use `press_sequentially` and then press `Enter`; wait for the list to re-render |

## Salesforce UI (Oct 2026)

| Failure | Likely cause | Concrete fix |
| --- | --- | --- |
| Clicks on subtab close buttons or dropdown items time out | A docked utility-bar panel (opened by an earlier step) covers the right side of the screen | Minimise the utility panel before clicking anything on the right; re-check after every step that opens it |
| Locator clicks a hidden element; next steps all fail | The console restores tabs from earlier sessions; duplicates sit in the overflow menu and match first | Close stale workspace/subtabs at the start of each take; when several elements match, click only visible ones (iterate, filter `is_visible()`) |
| Cancel/Save on a legacy screen does nothing | The screen is a Visualforce/managed-package page in an iframe; page-level locators never reach it | Close it via the console subtab close button, or locate the button inside the right `frame` |
| Sticky app header hidden under a platform bar in a custom React app | A fixed platform session banner (`sf-session-banner`) overlays the top of the page | Offset the app when the banner is present (`body:has(sf-session-banner) { padding-top: … }`) |
| A deploy "succeeds" but the app shows the old build | The deploy right after a build sent a stale file list (new hashed asset missing) | Check that the new hashed asset appears as `created` in the deploy result; redeploy the `dist` folder if not |

## Recording and display (Sep–Oct 2026)

| Failure | Likely cause | Concrete fix |
| --- | --- | --- |
| No capture video | Playwright FFmpeg/browser dependency missing | Run a smoke recording after installing pinned Playwright dependencies; system editing FFmpeg may not satisfy capture |
| `video.path()` hangs/fails | Context not closed or video reference lost | Save video handle, close context in `finally`, then await path before closing browser |
| Old take appears in build | Stale WebM or ambiguous selection | Use unique run directories, clean only run temp, and select one take in manifest |
| Page fills only the top-left quarter of the recording (Oct) | `record_video_size` set to viewport × device scale factor; the recorder captures CSS pixels | Set `record_video_size` equal to the viewport; keep `device_scale_factor` for crisp screenshots only |
| Viewer sees half a browser / window off-screen (Oct) | Window larger than the target display, or positioned in the wrong global coordinates on a multi-monitor setup | Size the window to fit the capture display; compute its global top-left (secondary display y = main height − display height on bottom-aligned macOS screens); assert `window.screenX/Y/outerWidth/outerHeight` lie inside the display before recording and save a real display capture (`screencapture -D <n>`) to look at |
| Browser lands on the external monitor although the user asked for the laptop screen (28 Oct 2026) | Display layout read earlier in the session was reused; the user had since made the external monitor the main display, so the laptop's global origin moved from (0,0) to (-1512,458). `screencapture -D 1` is the main display, not necessarily the laptop | Read the layout again right before every window placement and take (`CGDisplayIsBuiltin` per screen); place the window from those bounds, assert `screenX/Y/outerWidth/outerHeight` lie inside the built-in display, and capture the display whose pixel size matches the built-in one before recording |
| Cursor jumps to the wrong place on a monitor left of the main one (28 Oct 2026) | `cliclick m:-540,685` treats a leading minus as a relative move | Use absolute syntax `cliclick m:=-540,=685`; read back with `cliclick p` and assert |
| `screencapture -v` take is under a second long or "Failed to save to final location" (28 Oct 2026) | Stopping with SIGINT truncates; a relative output path fails | Record with `-V <seconds>` and an absolute path; trim the idle tail in editing |
| Coworker answer never scrolls into view during a take (28 Oct 2026) | The whole Lightning page scrolls (`document.scrollingElement`), not an inner chat panel; picking the largest `overflow:auto` element hit a results table | Follow and read through by scrolling the page; re-measure the bottom while scrolling because answers grow as they render |
| Agent "finished" too early; Confirm step missing (28 Oct 2026) | Quiet seconds while Coworker shows "Thinking" or retries ("Taking another look") looked like completion | Treat Thinking/retry text and a Stop button as busy; require ~15 s of no change |
| Delegated agent (Coworker → custom agent) asks for the account again (28 Oct 2026) | Page context isn't passed in the hand-off | Put the account in the prompt; script answers for the agent's clarifying questions |
| Parallel OCR returns empty text from Python subprocess (28 Oct 2026) | Tesseract inside a Python thread pool wrote nothing | Run `tesseract img base` through `xargs -P 6` with `OMP_THREAD_LIMIT=1` |
| Coworker page opens empty although a question was typed in the search panel (28 Oct 2026) | The panel's Ask button opens the Coworker page but drops the text | Click Ask, then type in the Coworker composer; Return did not send there — click **Send** |
| A "close" click opened another tab; the system banner stayed (28 Oct 2026) | A generic `/close/i` button match hit an unrelated control | Close the system message with its own link: `div.slds-notify_alert.system-message` → `a.close-btn` |
| Feedback modal ("Why wasn't it helpful?") in the middle of a take (28 Oct 2026) | A stray click while the operator used the machine landed on the thumbs icons | Reserve mouse and keyboard for the take; assert the cursor position after each click; cancel the modal, submit nothing |
| FFmpeg `avfoundation` "Capture screen 0" recorded the phone camera (28 Oct 2026) | Device indexes shift when an iPhone camera (Continuity) is attached | Don't record screens with avfoundation; use `screencapture -v -D <n>` and verify the display by pixel size; delete accidental camera frames |
| Screenshot shows an hour-old state (28 Oct 2026) | `screencapture` didn't overwrite an existing file name | Use a new file name per screenshot (timestamp) |
| Working scripts and state gone the next morning (29 Oct 2026) | macOS cleared `/tmp` overnight | Keep scripts, beat times and configs in the git-ignored production folder; `/tmp` only for raw exports that may be lost |
| `sf agent preview start --api-name SearchAgent`: "Invalid user ID provided on start session" (28 Oct 2026) | No agent user on the org's agents; the Coworker Search Agent has no Agent Script file | Test and record Coworker in the browser |
| Delegated agent shows the right time in chat but saves the record in another time zone (28 Oct 2026) | Agent-side date conversion | Query the saved record after a write take; don't show saved times until verified; report the defect |
| Narration line plays before the answer is on screen (28 Oct 2026) | Beat anchor matched navigation text ("Opportunities & Tenders") | Anchor on text unique to the answer; check the computed times against the frames |
| Homebrew FFmpeg: no `drawtext` / `subtitles` (28 Oct 2026) | Built without freetype and libass | Use the `imageio-ffmpeg` binary for titles and captions |
| Long capture session interrupted (Oct) | Mac went to sleep or the display locked | Run `caffeinate -dimsu -t <seconds>` for the whole session; stop it when done |
| A capture-script fix seems to have no effect (Oct) | An in-place patch failed (assertion or no match) and the script still runs the old code | After patching, grep for the new code and confirm the run log shows the new markers (e.g. the screen-check line) |

## Service console capture (Nov 2026)

| Failure | Likely cause | Concrete fix |
| --- | --- | --- |
| "Ready, set, record!" recording-consent dialog covers voice call pages for minutes (7 Nov 2026) | Salesforce Voice asks every user once; closing with X only postpones it | Ask the user which answer to give, click it once before the take; never answer it on their behalf unasked |
| A helper meant to close dialogs closed the voice call workspace tab (7 Nov 2026) | `get_by_role("button", name="Close")` matches by substring ("Close VC-…") | Scope to visible dialogs and use `exact=True` |
| Clicks in the Enterprise Knowledge panel time out (`ek_dropdown_overlay intercepts pointer events`) (7 Nov 2026) | The Recent Searches dropdown overlay stays open after a search | Press Escape, then focus or click via `element.click()` in JS |
| Takes land on the external monitor although the laptop was required (7 Nov 2026) | A monitor was plugged in mid-session and became main; `screencapture -D 1` followed it | Before every take, find the built-in display (`CGDisplayIsBuiltin`), place the window in its global bounds and pick the `-D` index whose pixel size matches it |
| Edge window rejected by the placement check by 5 pt (7 Nov 2026) | Window height plus menu-bar offset exceeded the display height | Size the window to display height − 32 pt |

## Editing, narration and claims (Sep 2026)

| Failure | Likely cause | Concrete fix |
| --- | --- | --- |
| PDF/video shows old content | Renderer cache or stale output | Delete the exact generated target, rebuild from current sources, verify timestamps/hash, and never treat generated output as source |
| Text overflows card/banner | Fixed box without measurement | Wrap/measure, constrain font, add safe margins, and fail generation on clipping |
| Audio/caption ends mid-sentence | Duration cut applied after narration | Rewrite or retime at sentence boundaries; regenerate captions from final audio |
| Stretched video | Non-square SAR or forced scaling | Scale/pad/crop intentionally and apply `setsar=1`; verify with media probe |
| Concat freezes or drifts | Incompatible streams copied without normalization | Re-encode all scenes to one resolution, codec, frame rate, time base, pixel format, audio layout, and SAR |
| Privacy leak after "clean" capture | Menu, overlay, frame transition, subtitle, metadata, or filename missed | Extract frames/contact sheet, OCR high-risk frames, scan text/metadata, re-render, and rescan |
| Audio metrics reported as listening | Automated decode/peak/silence checks were mistaken for subjective QA | Report objective measurements as such and claim listening only after a human hears the full track |
| Fallback wording is confusing | Narration still implies live proof | Name the evidence level directly: "conceptual flow," "narrated authenticated footage," or "illustrative example—not a live result" |
| Capture failure hidden by edit | Failed interaction removed while success is implied | Keep a disclosure, remove the claim, or recapture; never fabricate the result |
| Narration overclaims the source system | "zero copy from Snowflake" asserted for data that arrives via a different DLO/connector | Match the claim to the real Data 360 stream (e.g. marketing data via Snowflake zero copy yes; contract data via its own CLM DLO — say "Data 360," not "Snowflake") |
| Org-internal name leaks into a customer asset | Sandbox/instance name (e.g. a POC sandbox name) used in a title/kicker/VO | Use product/architecture names in titles; keep org/instance names out of on-screen text and narration |

## Conflicting guidance

- **Browser for automation.** Recommended: Chrome CDP when remote debugging can be enabled
  (stable DOM identity, network, uploads). On managed Macs the default Chrome profile blocks it
  (Aug 2026); use the isolated Edge CDP profile from `scripts/start-edge-cdp.sh` instead. macOS
  Harness `mac.*` (screenshots, keys, Accessibility) still applies to native apps, browser
  chrome and dialogs.
- **Headless vs headed.** Headless is fine for record pages and backstage screenshots;
  streaming agent surfaces (Ask / Coworker) must be captured headed (Sep 2026).
- **Driving the agent.** Programmatic `open(agentId)` + `execute()` looks faster but raced the
  panel switch (Oct 2026). For footage, always go launcher → picker → verified header → typed
  prompt.

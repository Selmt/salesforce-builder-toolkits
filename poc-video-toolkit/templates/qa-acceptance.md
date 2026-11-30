# <Demo title> — QA Acceptance

Record commands, measurements, exceptions, and human approvers in the private
production validation report.

## Truth and story

- [ ] The scenario has a persona, business trigger, decision, action, and outcome.
- [ ] One coherent context is maintained and each prompt builds on the prior turn.
- [ ] Every claim matches its visible evidence level and approved script.
- [ ] Every scene labeled live continuously shows prompt entry, submit,
      progress/wait, completed response render, and human-readable response review.
- [ ] Screenshot sequences, card slideshows, screenshot timelapses, static B-roll,
      and Ken Burns animations are labeled animatic/illustrative, never live.
- [ ] Static-frame percentage and scene-change distribution were measured; authentic
      model waits were reviewed in context rather than classified as fake imagery.
- [ ] Silent proof cuts received human approval before narration/editing.

## Identity, completion, and scrolling

- [ ] Visible agent header/greeting, host/context, and current record match the
      approved per-page manifest in every take.
- [ ] Launcher success, input acceptance, queue state, and completed response are
      separately evidenced.
- [ ] Completion includes send re-enabled, no spinner/typing indicator, stable final
      container, and unchanged text over the defined stability window.
- [ ] Long answers use natural scrolling in the visible internal conversation
      container; global page does not move.
- [ ] Scroll telemetry progresses to the bottom; meaningful sections and bottom are
      held long enough to read.
- [ ] No invisible jumps, cut-off answers, or missing bottom sections remain.

## Writes and incidents

- [ ] Every write has per-take authorization/cap, safe demo data, unique
      `[DEMO VIDEO]` subject, preview/confirmation, and duplicate check.
- [ ] Proposed actions were not executed without authorization.
- [ ] Creation, activation, and publication boundaries were approved separately.
- [ ] Private IDs and cleanup steps are tracked outside footage and reusable source.
- [ ] Any unintended modal was cancelled without input/save and followed by a
      read-only no-write audit; no automatic deletion was attempted.
- [ ] Stop-the-line incidents and accepted exceptions are documented.

## Media and readability

- [ ] Recorder process was verified active before each claimed capture.
- [ ] Selected media exists and full audio/video streams decode end to end.
- [ ] Motion and scene-change checks detect no slideshow substitution, freezes, or
      accidental static replacement.
- [ ] Resolution is 1280×720, SAR 1:1, video H.264/yuv420p, and audio AAC.
- [ ] Every tiled/cropped view remains readable at delivery resolution.
- [ ] No global scrolling, cursor hunting, errors, clipped UI, black frames, or
      missing response content remains.
- [ ] Captions cover all spoken content and avoid important UI/disclosure areas.

## Narration

- [ ] The ElevenLabs API key stayed in the environment; no credentials, secrets,
      or cloned user voice were exposed.
- [ ] Multiple voice auditions were reviewed and a human selected the voice.
- [ ] Narration began only after silent proof approval.
- [ ] Pronunciation, conversational phrasing, pacing, and natural pauses were checked.
- [ ] Decode, duration, peak/clipping, silence, and effective pacing checks passed.
- [ ] Human subjective listening passed separately from objective audio checks.

## Privacy and release

- [ ] Sampled-frame OCR plus targeted high-risk frame review passed.
- [ ] Video, audio, captions, overlays, filenames, diagnostics, and metadata are
      client-neutral and secret-free.
- [ ] Private diagnostic screenshots were deleted after use.
- [ ] Manifest identifies one unambiguous release candidate.
- [ ] Reproduction commands, tool versions, measurements, and deviations are recorded.
- [ ] Final human approval is recorded; publishing/sending remains a separate action.

# POC video toolkit

Producing truthful, sub-five-minute executive demo videos of an Agentforce / Data 360 POC from
the project that built it: storyboard and talk track for review, silent live-proof capture of
the Salesforce UI, ElevenLabs v3 narration, assembly with FFmpeg, and
QA before release.

Built Aug–Oct 2026 across several POC productions (seller assistant, service case panel,
sales coach, data segmentation agent, architecture explainers). Packaged from the
 repo, which keeps the working project and the private,
git-ignored production artifacts.

## Contents

| Path | What it is |
|---|---|
| `AGENT_INSTRUCTIONS.md` | The workflow and approval gates to give an AI agent. **Start here.** |
| `PLAYBOOK.md` | The full production playbook: story design, evidence levels and labels, channels (direct agent / Coworker / Slack), capture runbook and hard gates, safe targeting, completion detection, scrolling, privacy, narration, captions, assembly, checklists, app context, backstage capture, architecture videos |
| `GOTCHAS.md` | Every capture, UI, recording and editing failure met so far, with cause and fix, dated |
| `coworker/README.md` | Recording Agentforce Coworker training and demo videos: story from production session traces, Coworker vs custom-agent roles, UI facts, capture, QA, edit, beat narration, deck slides (Oct 2026) |
| `scripts/coworker/` | Coworker driver and take runner (real clicks, page scrolling, delegation answers), QA scan, cut editor, beat narration, production-flow analysis |
| `templates/coworker-chapters.md` | Chapter plan for a "day with Coworker" series |
| `templates/storyboard.md` | Brief, evidence matrix, timed scenes and production checklist |
| `templates/capture-runbook.md` | Per-take hard gates, session manifest, completion contract, incident handoff |
| `templates/qa-acceptance.md` | Proof, motion, scrolling, media, privacy and approval checks |
| `scripts/tts.py` | ElevenLabs v3 narration via the ElevenLabs API (needs `ELEVENLABS_API_KEY`) |
| `scripts/start-edge-cdp.sh` | Starts an isolated Edge profile with CDP on port 9333 for deterministic browser control |
| `rules/poc-video-workflow.mdc` | Short always-on rule for a video project (`.cursor/rules/`) |
| `skills/macos-harness/SKILL.md` | Operating rules for macOS Harness (screenshots, PID-targeted input, Accessibility, CDP) |

## Quick start

From the source project (the one that holds the POC), tell the agent:

```text
Follow ~/path/to/Toolkits/poc-video-toolkit/AGENT_INSTRUCTIONS.md. The source project is the
current workspace. Build an executive demo video for <audience and purpose>. Read <story or
requirements>. Do not record until I approve the storyboard and full script.
```

Keep production files under an ignored `artifacts/<slug>/` folder, never in the toolkit.

Narration, once the silent proof cut and voice audition are approved:

```bash
uv run scripts/tts.py --voice-id <voice-id> --input artifacts/<slug>/script.md \
  --output artifacts/<slug>/narration.mp3 --model eleven_v3 --language en
```

Browser for capture when the managed Chrome profile blocks remote debugging:

```bash
./scripts/start-edge-cdp.sh
BU_NAME=poc-edge BU_CDP_URL=http://127.0.0.1:9333 macos-harness <<'PY'
print(browser.page_info())
PY
```

## Setup

- Python 3.12+ and [`uv`](https://docs.astral.sh/uv/).
- FFmpeg: `imageio-ffmpeg` (`uv run --with imageio-ffmpeg python -c "import imageio_ffmpeg;
  print(imageio_ffmpeg.get_ffmpeg_exe())"`) for editing; Playwright needs its own pinned
  FFmpeg for recording — run a five-second smoke capture first.
- macOS Harness (`browser-use/macos-harness`, Python 3.12) with Accessibility, Screen Recording
  and event posting granted. Check with `macos-harness doctor`; only run
  `macos-harness doctor --request` after the user agrees.
- `ELEVENLABS_API_KEY` in your environment for `scripts/tts.py` (never commit it).
- Edge profile lives in `~/.poc-video-creation/edge-profile` (override with `POC_EDGE_PROFILE`,
  port with `POC_EDGE_CDP_PORT`). Log in there only to approved demo orgs.

## The things that will bite you

1. "Live" means continuous prompt entry, submit, wait, completed response and a readable
   scroll through it. Screenshot sequences are animatics and must be labelled as such.
2. A disabled input, a queued first turn or "Thinking" is a capture problem, not proof the
   agent is unavailable.
3. The same record shows different cards per Lightning app; deep-links reset the app.
4. Silent proof cuts are approved before narration or editing starts.
5. Raw recordings and renders contain customer data: keep them ignored, never `git add -f`.

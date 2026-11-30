---
name: macos-harness
description: Control a Mac with screenshots, PID-targeted input, Accessibility, Apple Events, Browser Harness CDP, and filesystem access.
---

# macOS Harness

Use one bounded CLI call per decision point:

```bash
macos-harness <<'PY'
app = "Finder"
frame = mac.see(app)
print(frame)
PY
```

The CLI preloads `mac`, `browser`, `Path`, and `subprocess`. Prefer the six core
operations: `mac.see`, `mac.key`, `mac.type`, `mac.click`, `mac.ax`, and
`mac.script`.

## Operating rules

- Bundle deterministic, reversible steps, then verify the final state once.
- Stop for ambiguous identity, new coordinates, irreversible actions, or an
  unexpected state.
- Prefer a known AppleScript command, then vision/keyboard, then verified
  coordinates. Use targeted Accessibility queries when semantic identity matters.
- Input targets an already-running app PID. Do not activate or raise an app.
- Coordinates must come from the latest screenshot of that window.
- Never use fixed coordinates for Salesforce business controls. Use visible
  role/name/label or stable DOM/Accessibility handles and enforce sensitive-label
  denylists.
- Verify the intended browser PID, display, host/context, current record, and
  visible active-agent header before typing or clicking. Hidden duplicate elements
  do not establish identity.
- Filter duplicate browser inputs by visibility, bounding box, and strict panel
  containment.
- After one verified failure, switch method or stop; do not repeat blind input.
- Use `browser` for DOM, tabs, network, downloads, and uploads. Do not use
  Accessibility as a substitute for CDP inside a web page.
- Tell the user when input control is exclusive and explicitly release it.
- If an unintended modal opens, enter/save nothing, close with named `Cancel`, and
  require a read-only no-write audit. Never auto-delete as remediation.

## Permissions

`macos-harness doctor` inspects permissions without prompting. Run
`macos-harness doctor --request` only after explicit user approval. Accessibility,
Screen Recording, and event posting are global permissions; Apple Events
Automation is per target.

Chrome must have **Allow remote debugging for this browser instance** enabled.
Chrome shows an expected Allow popup for each new harness connection.

Managed default profiles may block CDP. An isolated Edge CDP profile may use an
existing approved Salesforce CLI front-door session only when the temporary token
is never printed, logged, or persisted. Never copy cookies or automate
credentials, passkeys, or SSO, and verify login opened in the intended browser.

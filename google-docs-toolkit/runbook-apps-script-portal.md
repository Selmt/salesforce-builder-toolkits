# Runbook: share Google Docs as web pages with an Apps Script portal

Dated 2026-12-01. Use when a set of Google Docs in one Drive folder should be browsable as web pages by
named people, without copying the documents anywhere else. Template: `templates/apps-script-portal/`.

## What it does

`doGet()` serves a single-page site (home page with cards by group, search, reader with sidebar and in-page contents, progress bar) over the Google Docs in one Drive folder. Docs are fetched as HTML through the Drive export, cleaned of Google styles and restyled; images are inlined with the viewer token. Edit `GROUPS` in `Code.gs` to group documents. The web app
runs as the viewer (`USER_ACCESSING`), so Drive sharing stays the access control. Editing a doc updates the
page; there is no publish step.

## Steps

1. Create a standalone Apps Script project at script.google.com and note the script id (the long id in the
   project URL).
2. Turn on the Apps Script API for the user: script.google.com/home/usersettings. Without it `clasp push`
   fails with "User has not enabled the Apps Script API". It can take a few minutes.
3. `npm i -g @google/clasp`, then `clasp login` once (browser consent, cannot be done headlessly).
4. Copy `templates/apps-script-portal/` into the project folder, set `FOLDER_ID` in `Code.gs`, and write
   `.clasp.json`: `{"scriptId":"<SCRIPT_ID>","rootDir":"."}`.
5. `clasp push --force`, then `clasp create-deployment -d "<label>"`. The deployment id forms the URL:
   `https://script.google.com/macros/s/<DEPLOYMENT_ID>/exec`, or for a domain-only app
   `https://script.google.com/a/macros/<DOMAIN>/s/<DEPLOYMENT_ID>/exec`.
6. Later changes: `clasp push --force`, then `clasp update-deployment <DEPLOYMENT_ID>` to keep the same URL.
   A new `create-deployment` gives a new URL.

## Access setting: check the domain policy first

| `webapp.access` | Who can open it | Note |
|---|---|---|
| `DOMAIN` | Users of your own Workspace domain only | Works everywhere; no use for clients |
| `ANYONE` | Anyone with a Google account | Can be disabled by the domain admin |
| `ANYONE_ANONYMOUS` | Anyone, no login | Usually disabled as well |

## Limits

- No custom domain. The page runs in a frame on a Google-owned address.
- Viewers approve the Drive read-only scope on first use; outside users may see an unverified-app notice.
- Export HTML of a doc loses some Doc styling; check tables and images once.
- Sharing with named clients works through Drive sharing only if the client has a Google account.
- For clients without Google accounts use another host (see `README.md`, "Sharing with clients").

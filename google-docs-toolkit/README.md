# Google Docs toolkit

Turning Markdown into a client-readable Google Doc through the Google Workspace MCP, and editing
that doc afterwards without losing the user's changes.

## Contents

| File | What it is |
|---|---|
| `AGENT_INSTRUCTIONS.md` | The workflow to give an AI agent: source in Markdown, convert, import, verify, table of contents, in-place edits |
| `GOTCHAS.md` | Every failure met so far, with the cause and the fix: spacing, line breaks, internal links, insert-text style inheritance, bullet nesting tabs, duplicate drafts |
| `scripts/md_to_gdoc_html.py` | Markdown to inline-styled HTML that keeps paragraph spacing, heading sizes, shaded table headers and call-out boxes after import |
| `runbook-apps-script-portal.md` | Serve a Drive folder of Google Docs as web pages with an Apps Script web app and `clasp` (template in `templates/apps-script-portal/`) |
| `templates/client-doc-checklist.md` | What to check and remove before a document goes to a client |

## Quick start

```bash
python3 scripts/md_to_gdoc_html.py my-doc.md --note "Use of Data 360:" > /tmp/my-doc.html
```

Then pass the file's content to `import_to_google_doc` with `source_format: "html"`. Ask the
user to add the clickable table of contents (Insert → Table of contents → With blue links).
Make later changes in place with `batch_update_doc`.

## MCP setup

- Namespace: `plugin-google-workspace-google-workspace`. The `user-vmcp-google-workspace`
  namespace offers the same tools but was not connected during testing.
- Tools used: `import_to_google_doc`, `get_doc_as_markdown`, `get_doc_content`,
  `inspect_doc_structure`, `batch_update_doc`, `find_and_replace_doc`, `update_drive_file`.
- Requirements: `pandoc` on the local machine (`brew install pandoc`).

## Worked example

A life-sciences customer's "AI use cases today and in future" client document (October 2026). The
Markdown source lives in that customer's private project. It is not copied here because it is
customer-specific.

## Sharing with clients

| Option | Who can open it | Effort | Note |
|---|---|---|---|
| Drive folder or Doc link | Named people with a Google account | None | Default |
| Publish to the web (Doc) | Anyone with the link | One manual click per doc | Public; the domain admin can block it |
| Google Sites | Named or public | Low, built by hand (no API tool) | Menu and embeds |
| Apps Script portal | Named Google accounts, or own domain only | Low (see runbook) | Often limited to the own domain by admin policy |
| Static host (GitHub Pages, Netlify, Vercel) | Public URL | Low, from Markdown | Needs security approval for customer content. A GitHub Pages project URL contains the repo name; a custom domain or a `<account>.github.io` site avoids it. A private repo needs a paid plan for Pages |
| Experience Cloud site | Login for named clients | Higher | Stays inside the platform security boundary |

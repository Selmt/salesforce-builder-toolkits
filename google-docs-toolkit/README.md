# Google Docs toolkit

Turning Markdown into a client-readable Google Doc through the Google Workspace MCP, and editing
that doc afterwards without losing the user's changes.

## Contents

| File | What it is |
|---|---|
| `AGENT_INSTRUCTIONS.md` | The workflow to give an AI agent: source in Markdown, convert, import, verify, table of contents, in-place edits |
| `GOTCHAS.md` | Every failure met so far, with the cause and the fix: spacing, line breaks, internal links, insert-text style inheritance, bullet nesting tabs, duplicate drafts |
| `scripts/md_to_gdoc_html.py` | Markdown to inline-styled HTML that keeps paragraph spacing, heading sizes, shaded table headers and call-out boxes after import |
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

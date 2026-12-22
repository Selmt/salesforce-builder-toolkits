# Gotchas: Google Docs via the Google Workspace MCP

Each item was hit while building a client document (October 2026).

## Import

| Symptom | Cause | Fix |
|---|---|---|
| `Path does not exist` for a local `.docx` or `.html` | The MCP server runs remotely and cannot read local files | Pass HTML as `content`. Binary formats (DOCX) cannot be uploaded from the local machine with these tools. |
| `{"error":"Not connected"}` | The `user-vmcp-google-workspace` server is down | Use `plugin-google-workspace-google-workspace`, which has the same tools |
| Text is crammed together, with no space between paragraphs | Google ignores default HTML spacing and `<style>` blocks | Inline styles on every element (`scripts/md_to_gdoc_html.py`) |
| "Prepared for / Prepared by / Date" run into one line | Markdown joins consecutive lines into one paragraph | End each line with a backslash, which pandoc renders as `<br />` |
| Each label is glued to its text, as in "A1. Brief: *Native* Before a customer…" | Same reason | Backslash line break after the label line |
| The new doc is named only up to the first full stop, for example "A.B.C. Report" becomes "A" | `import_to_google_doc` treats everything after the first `.` in `file_name` as an extension (2026-10-28) | Rename right after import with `update_drive_file` (`name`), or avoid full stops in `file_name` |
| The user has to share a new link after every update | Each `import_to_google_doc` call creates a new file; it cannot overwrite an existing doc (2026-10-28) | Rebuild in place with `scripts/md_to_gdoc_ops.py` (see `AGENT_INSTRUCTIONS.md` step 6) and trash the extra copies |
| `batch_update_doc` rejects the whole batch: `font_size Input should be a valid integer` | `format_text` accepts whole-number point sizes only (2026-10-28) | Use 9, 10, 11; nothing is applied when validation fails, so resend the full batch |
| Code blocks import as plain proportional text, without a box | Google Docs ignores `<pre>` styling on HTML import (2026-10-28) | The converter now turns fenced code blocks into a shaded one-cell table in Courier New, keeping line breaks and leading spaces |
| A six-column table is cramped | Portrait page width | Keep tables to about five columns, or tell the user to switch to landscape (File → Page setup) |

## Table of contents and internal links

| Symptom | Cause | Fix |
|---|---|---|
| Contents entries are plain text, not links | The import strips every `href="#…"` link. Both `id` targets and `<a name>` targets were tested and lost. | Have the user insert **Insert → Table of contents → With blue links** |
| No tool to add a table of contents | `batch_update_doc` has no table-of-contents operation | Same as above |
| The user replaced the fake list, and one line ("Glossary") remained | A bulleted contents list inserted by the agent is easy to delete only partly | Do not insert one. If one exists, check for leftovers after the user replaces it. |
| Table of contents entries lead to the wrong heading | Every `<hr>` (Markdown `---`) before a heading was imported *inside* that heading paragraph, as its first element. In `inspect_doc_structure`, the heading's index range is one longer than its text. | Do not use `---` separators; the converter now drops `<hr>`. To repair an existing doc: inspect, then delete one character at the start index of each affected heading (bottom-up, in one batch, right after the inspect), check that the text is unchanged, and ask the user to refresh the table of contents. |
| You cannot see the table of contents in `get_doc_content` or `get_doc_as_markdown` | These exports omit it | `inspect_doc_structure` (detailed) shows an element with `"type": "table_of_contents"` and its index range |

## Editing in place

| Symptom | Cause | Fix |
|---|---|---|
| Inserted lines take on heading style | `insert_text` inherits the style of the paragraph at the insertion index | Set `named_style_type` with `update_paragraph_style` right after inserting |
| Literal tab characters appear, sometimes at the end of the previous line | `create_bullet_list` with `nesting_level` inserts tabs, and the second range shifts by the first tab | Do not use `nesting_level`. Indent with `update_paragraph_style` (`indent_start: 72`, `indent_first_line: 54`). |
| `find_replace` changed every matching cell | It replaces all occurrences; it cannot target one table cell | Pick unique text, edit the cell by hand, or re-import |
| A replaced bold phrase shows `****` in the Markdown export | The export splits bold runs at the replacement boundary | Harmless. The doc looks normal. |
| Lists appear as `- [ ]` in `get_doc_as_markdown` | Export artifact | Harmless. They are normal bullets in the doc. |
| `## ---` before a heading in the export | Export artifact for a horizontal rule followed by a heading | Harmless |
| An index-based delete removed real letters from 12 words, such as "Over" → "Oer" | The user edited the doc (refreshed the table of contents and added blank lines) between the agent's `inspect_doc_structure` and its `batch_update_doc`, so every index had shifted by 22 | Prefer `find_replace`, which uses no indices. For index edits, inspect immediately before the batch, tell the user not to edit during that step, and afterwards compare all paragraph texts before and after. Repair damaged words with `find_replace` on the damaged spelling. |
| `inspect_doc_structure` returns zero elements | The doc has tabs and no `tab_id` was given | Pass `tab_id: "t.0"` |
| An in-place rebuild is too large for one `batch_update_doc` call (about 95 KB for a 34,000-character doc) | The ops file cannot be handed to the tool from disk; the MCP sandboxes do not whitelist Google Workspace tools (2026-11-03) | Send the `insert_text` op alone, then the style ops in batches of about 110 (12 to 15 KB each). Before styling, check the reported document length equals 1 + UTF-16 length of the text + 1; a mismatch means the text did not arrive exactly and every style index would be wrong |
| A table lands in the wrong place during a rebuild | `create_table_with_data` calls sent in parallel can execute in any order; a lower table inserted first shifts the index of the one below (2026-11-03) | Insert tables one call at a time, bottom-up, then check with `inspect_doc_structure` that the tables appear in the planned order and sizes |
| Document explodes to hundreds of pages (one line per page) after `update_paragraph_style` | `line_spacing` in `batch_update_doc` takes a multiplier (`1.15`), not a percentage (`115`); passing `115` sets 115× line spacing (2026-12-22) | Always pass a decimal multiplier (e.g. `1.15`, `1.08`). Verify layout by exporting a temporary PDF (`export_doc_to_pdf`), checking page count with `pdftotext`, then trashing the temporary PDF |

## Housekeeping

- Every `import_to_google_doc` call creates a **new** doc. After several rounds, the user's Drive
  holds many drafts with the same name. Prefer in-place edits. When you must re-import, give the
  user the new link and say which older copy can be deleted.
- A re-import loses anything the user changed by hand in the old copy, for example the table of
  contents.

## Apps Script portal (2026-12-01)

| Symptom | Cause | Fix |
|---|---|---|
| `clasp push`: "User has not enabled the Apps Script API" | The API is off per user | Turn it on at script.google.com/home/usersettings, wait a few minutes |
| `clasp push`: "No credentials found" | No `clasp login` yet | `clasp login` in a terminal; it needs a browser |
| `clasp create-deployment`: "ANYONE access has been disabled by your domain administrator" | The Workspace admin blocks web apps open to any Google account | Use `"access": "DOMAIN"` (own domain only) or host elsewhere for clients |
| `clasp list-deployments` shows only `@HEAD` | No versioned deployment was created yet | `clasp create-deployment`; share the versioned id, not `@HEAD` |
| `set_publish_settings` does not publish a Doc | The tool only handles Forms | "Publish to web" is a manual click in the Doc |

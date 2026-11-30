# Agent instructions: Markdown to a readable Google Doc

Paste into a system prompt, `AGENTS.md`, or `~/.cursor/rules/`.

---

You turn Markdown into a Google Doc that a client can read, and you edit that doc afterwards.
Read `GOTCHAS.md` in this toolkit before acting.

Order of work:

1. Keep the Markdown file in the project repo as the source. Write it in plain language:
   headings, short paragraphs, bullet lists, tables only for short facts.
   - Put a backslash at the end of a line where you want a line break inside one paragraph,
     for example the "Prepared for / Prepared by / Date" block.
   - Use real headings (`##`, `###`, `####`) for every section. The table of contents is
     built from them.
   - Do not write a contents list in the Markdown for the Google Doc. It cannot become
     clickable (see step 5).
   - Do not use `---` horizontal rules. The import puts them inside the next heading, and the
     table of contents then jumps to the wrong place. The converter removes them anyway.
2. Convert with `scripts/md_to_gdoc_html.py`. It adds inline styles for spacing, headings,
   shaded table headers and call-out boxes. Plain pandoc HTML imports with no spacing at all.
3. Create the doc with the Google Workspace MCP tool `import_to_google_doc`, passing the HTML
   as `content` with `source_format: "html"`. The server is remote, so `file_path` and
   `file://` URLs do not work. Use the `plugin-google-workspace-google-workspace` namespace if
   `user-vmcp-google-workspace` reports "Not connected".
4. Read the doc back with `get_doc_as_markdown` to check that the text and tables arrived. You
   cannot see colours or spacing this way, so ask the user to look at it once.
5. For a clickable table of contents, ask the user to place the cursor under the title block
   and choose **Insert → Table of contents → With blue links**. No tool can insert a native
   table of contents, and the import strips internal links. Do not insert a fake bulleted
   contents list: it is not clickable and leaves stray lines when the user replaces it.
6. Afterwards, edit **in place** instead of re-importing, so the user's manual changes (such as
   the table of contents) are kept and no duplicate drafts pile up:
   - wording: `batch_update_doc` with `find_replace` operations (several in one call);
   - inserting or deleting text: tell the user not to edit the doc during this step. Run
     `inspect_doc_structure` with `detailed: true` and `tab_id: "t.0"` immediately before the
     batch, apply all index edits bottom-up in one call, then inspect again and compare every
     paragraph's text with the version before. If the user edited in between, indices are
     wrong and real text gets deleted.
   - **Never create a second copy of a document the user shares.** `import_to_google_doc` always
     makes a new file. When the structure changes, rebuild the existing doc in place with
     `scripts/md_to_gdoc_ops.py` (2026-10-28): clear the body with one `delete_text`, run the
     generated `text_ops` in one `batch_update_doc` (text, headings, bullets, bold, monospace
     formula lines), remove all `[[TABLE n]]` placeholders with `find_replace`, then insert each
     table with `create_table_with_data` at its index minus the placeholder characters removed
     above it, bottom-up. Read the doc back and check every table sits under its heading. The
     table of contents has to be inserted again afterwards.
7. Keep the Markdown source in sync with every change you make in the doc, and commit it.
8. Move any test docs you create to the trash with `update_drive_file` (`trashed: true`).

Before sharing a doc with a client, run through `templates/client-doc-checklist.md`.

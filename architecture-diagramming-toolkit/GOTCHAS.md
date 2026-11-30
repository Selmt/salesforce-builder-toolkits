# Gotchas: architecture diagrams

Field-tested traps, newest first. Each entry says what went wrong, how to spot it and what to do.
Source for the October 2026 entries: a service-cloud AI POC architecture set that the customer-side
architect rejected twice before the approach in `PLAYBOOK.md` §15–§18 was accepted.

## Deliverable quality

**0. Cards in columns are not an architecture diagram.** (Oct 2026)
The second set — tidy SLDS-coloured cards in auto-layout columns with "→" glyphs between them —
was rejected with "it is just boxes, does this look like an architecture?". It doesn't: there are
no boundaries showing where things run, no product icons, and no connectors between specific
components. Keep card grids for capability maps, swimlanes and inventories. The headline solution
view needs nested boundaries (org → platform areas), SLDS standard icons on each component,
components placed by where they run, and real routed connectors with numbered verb [protocol]
labels (`iconCard`, `boundary`, `connector` in `templates/figma-architecture-kit.js`). Build that
view first; the other views are drill-downs from it.

**0a. A use-case path that only shows hops doesn't explain the solution.** (Oct 2026)
Asked "do you understand how it works from this?", the honest answer was no: the views showed which
components a request touched but not the decisions (comparator rules, review level, confidence use,
retry, error handling, when nothing is written). Add the trigger and end, the decision table and the
failure paths (`PLAYBOOK.md` §17a), and check each claim in code — two were wrong on first draft
("user mode" where the class is only `with sharing`; one write field instead of three).

**1. Mermaid auto-layout renders are not stakeholder deliverables.** (Oct 2026)
The first set passed every checklist item and was still rejected as "I don't like these types of
diagrams" — rightly. Symptoms: header and legend drawn as nodes that the layout engine places among
the architecture boxes; `flowchart LR` producing a 6000 px strip with 8 px text; `TB` producing a
tall column; every box carrying three lines of technology text; generic shapes with no hierarchy.
Use Mermaid / PlantUML for diffable source and developer sequences. For anything a stakeholder or
architect will look at, build fixed-layout frames (Figma with `templates/figma-architecture-kit.js`,
or Lucid with exact x/y) or use the branded PlantUML/BPMN pipeline in `scripts/branded/`.

**2. Passing the checklist is not the same as a good diagram.** (Oct 2026)
"Every box has name, type and purpose" made every box a paragraph. Put the type in a small second
line, keep purpose to one short line, and move detail into a side note or the next level down.
Ask: would a reader outside the team explain it back without help (checklist last item)?

**3. One sprawling page per use-case group fails; split by question.** (Oct 2026)
Covering 11 use cases in 4 dense pages made each page answer nothing. The accepted set had one
reading path per audience (see `PLAYBOOK.md` §15) plus one component view per use case.

**4. "Planned" is a commitment; most external systems are only "potential".** (Oct 2026)
Drawing customer systems (classifier, copilot, knowledge base, complaint system) as "planned" made
the customer believe the solution depended on them. If the solution works standalone, say so on the
page and show external systems on a separate "options, not dependencies" view: per system, what it
would add, the extension point it would use, the candidate pattern, and the open question that
decides it. Never draw an unconfirmed interface as a live arrow.

**5. Design-time diagrams drift from the build.** (Oct 2026)
Sequence diagrams written before the build named classes that were never created, showed external
callouts that were never connected and missed the framework that was built later. Mark every
diagram "target design" or "as deployed" in its header. Before handing over, re-derive the low-level
views from code (`scripts/sf-extract-wiring.sh`) and grep every name.

**6. Don't put platform claims on a diagram that the repo doesn't prove.** (Oct 2026)
"Einstein Trust Layer (PII masking)" appeared on several diagrams; masking was not verified for the
templates in question. Label the box with what it is and leave behaviour claims to verified docs.

## Low-level (code-derived) views

**7. Classes instantiated from metadata look unused.** (Oct 2026)
Provider or strategy classes created with `Type.forName` from custom metadata have no callers in a
grep-based call graph. Read the metadata records (`sf-extract-wiring.sh` prints them) and draw
switched-off rows (`Active__c = false`) dashed.

**8. Grounding can live in the prompt template, not in Apex.** (Oct 2026)
A Data Library / search retriever referenced as `{!$EinsteinSearch:...}` inside a template is
invisible from Apex. Check templates for `EinsteinSearch:` before drawing where retrieval happens.

**9. Check model pinning per template.** (Oct 2026)
Templates without `<primaryModel>` use the org default; others pin a model. Show which.

**10. Check sharing on the class that actually runs the query.** (Oct 2026)
A `with sharing` provider delegated SOSL to a `without sharing` helper. Label access from the class
that executes the query, and flag it — it's a finding, not a diagram detail.

## Figma (`use_figma`)

**11. Long identifiers break mid-word.** Insert zero-width spaces at camelCase/underscore boundaries
(snippet at the end of `templates/figma-architecture-kit.js`). Tell readers to copy names from code,
because the hidden characters break grep.

**12. Query by name right after a rename doesn't find the node.** `$fig.query()` with the new frame
name in the same script runs before the rename is flushed. Edit by node ID with the raw API after
`$fig` has flushed, or in a second call.

**13. One frame per call, at most 5 screenshots per call.** Build header/body/footer frames with a
placeholder body, then replace the body in a later call; screenshot each section and look for
clipped text before moving on.

**14. Use `.screenshot()` inside `use_figma` to verify.** `get_screenshot` returns a short-lived URL
that you would have to download; the figma-use skill forbids curling Figma URLs.

**15. Fonts.** Salesforce Sans has Regular, Bold and italics only; Inter needs "Semi Bold" with a
space. Load the font before editing `characters` with the raw API.

**16a. Committing a whole toolkit folder can silently revert files.** (Oct 2026)
Between two commits something restored older copies of `README.md` and `AGENT_INSTRUCTIONS.md`
in the working tree, and `git add <folder>` committed the old text. Before committing, run
`git diff --stat` and read every file the diff shrinks; stage files by name when other work is in
flight in the same repo.

## Lucid

**16. Lucid MCP can authenticate and still expose no tools.** (Oct 2026)
After `mcp_auth` succeeds, the namespace may list only `mcp_auth`. Re-authenticating doesn't help;
the user has to toggle the plugin in Cursor Settings → MCP or reload the window. Say so plainly
instead of claiming the diagram was created, and build in Figma meanwhile.

**17. Lucid import traps** (from an earlier engagement, Aug 2026):
`\n` in text is silently discarded — use `U+2028`; `fill.type` is required; a root
`"version": 1` beside `pages` is required; writes serialise (parallel calls return HTTP 409);
the whole document is one inline argument with no add-page call, so split large sets into two
documents; Lucid's PlantUML parser treats `//` as italics, so write `apex:`/`prompt:` without slashes;
a generated sequence diagram is one PlantUML string with no addressable items, so text edits mean
recreating the document (new URL). For wide swimlanes use
`lucid_create_diagram_from_specification` with `use_assisted_layout: false` and exact x/y.
*Superseded in part (Oct 2026, see #17a):* "no add-page call" applies only to the spec import;
`lucid_run_script` can add pages to an existing document.

**17a. Many pages in one document: build with `lucid_run_script`, one page per call.**
(Field service AI architecture build, 22 Oct 2026)
`scripts/lucid/drawio_to_lucid_script.py OUT.js "TITLE" FILE.drawio` turns a `.drawio` page into
a script that adds the page and creates native blocks, BPMN shapes, nested swimlane pools and
lines. A 50-page architecture set fits in one document this way. The traps:
- Each call is atomic and has a 25 s limit. Build one page per call (about 180 blocks and 70
  lines fit). Run calls strictly one at a time: parallel calls give HTTP 409, or both fail.
- Script results are proxies. Wrap them in `JSON.parse(JSON.stringify(x))` before reading.
- The `bpmn` and `swimlanes` skills are not loaded by default ("'bpmn' API is not loaded").
  Call `lucid_load_script_documentation` for both in every new session before building.
- Font size: drawio px × 0.45 = Lucid script pt.
- Blocks grow to fit their label at the default font before the text is shrunk. Re-apply the
  geometry afterwards (`resizeBlock` + `moveBlock`).
- `editBlockStyle` throws 422 when nothing changes, for example making an already transparent
  text block transparent. Wrap it in a try.
- `skills.basecanvasediting` has no `searchItems`. To find text, use `lucid_search_document`
  (`id`, `queries`); it returns the page index of each hit.

**17b. Navigation between pages.** (22 Oct 2026)
Use `skills.text.setLinkOnText({itemId, textAreaName:'Text', substring, link:'page://<pageId>',
occurrences:[1]})` to link text to another page. It does not work on line labels. Spec-import
`actions` (`gotoPage`) apply only to new imports. The pattern that worked:
- A Contents page with one linked line per page title.
- Above each page's header, a text block: "◀ Contents · ◀ previous · next ▶".
Order the pages with `skills.pages.setPageOrder(ids)`; it must list every page id. Links are
not underlined automatically, so set them blue and underlined, or readers won't see them.
Lucidchart is enough for this; Lucidspark adds nothing for page-to-page navigation.

**17c. `lucid_export_document_as_PNG` takes a 1-based `page` number.** (22 Oct 2026)
A `pageId` argument is silently ignored and page 1 is exported. Use `page`, and `bounding_box`
to crop.

**17d. BPMN layout from drawio needs post-processing.** (22 Oct 2026)
Message-flow labels on vertical dashed lines between pools land under the pool header. Move each
into the gap between the pools, beside the line. Clamp captions below tasks to the space between
neighbouring shapes and lane headers, keeping the longest word whole. Both are handled in
`drawio_to_lucid_script.py` (`place_flow_labels`, `fit_below_labels`).

**17e. Figma frames to native Lucid pages.** (Field service AI architecture build, 22 Oct 2026)
Pipeline in `scripts/lucid/figma/`:
1. Run `extract.js` through `use_figma` (read-only) to dump a frame.
2. Convert the dump with `figma_to_lucid.py FRAME.json "TITLE" OUT`, which uses `builder.js`.
3. Run each output with `lucid_run_script`, one call at a time.

Geometry is 1:1 and fonts are Figma px × 0.45. The traps:
- **The `use_figma` result is capped at about 48 KB.** Dump in a compact array format
  (`[type,x,y,w,h,{props}]`) and split large frames into several calls. If a result is cut off
  in the tool output, the full inline result is still in the session transcript (`.jsonl`); copy
  it from there instead of re-running.
- **Paste the scripts yourself.** Subagents asked to paste long generated scripts into
  `lucid_run_script` truncated or altered them. Keep the scripts compact (shared style and stroke
  tables, positional rows) so one page fits in one argument.
- **Don't load a builder stored in the document with `eval` / `new Function`.** The auto-mode
  safety check denies it. Paste the full script each time.
- **Lucid renders text a little wider than Figma.** Pad single-line text blocks
  (w + 4 + 4 %). Don't widen a block because its text overflows vertically: that hides the real
  problem and pushes it into the next column.
- **Figma hyperlinks:** read them with `getStyledTextSegments(['hyperlink'])`. NODE links give
  the target frame id. Map frame id to Lucid page id and re-create each link with
  `setLinkOnText` (`page_links_body.js`).

**17f. Long identifiers: Lucid ignores zero-width spaces.** (22 Oct 2026)
The Figma fix (#11, U+200B at camelCase and underscore boundaries) does nothing in Lucid. Text
blocks grow to the width of the longest unbreakable word, so `RecommendedPartsRetrievalProvider`
or `SVMXC__Service_Order__c` runs out of its card.
- **Fix:** insert real `"\n"` at the Figma break points. Measure each candidate line in Lucid
  (`setText`, resize to width 5, `inspect` the grown width), then restore x/y/w/h
  (`wrap_identifiers.js`).
- **When a break collides with the line below:** shrink that block's font in 0.15 pt steps
  until it fits on one line.
- **`setText` drops links on the text** (block styles survive). Re-apply the link afterwards.
- **Pasting:** use `\u200b` escapes in pasted script source. Invisible characters can be lost
  when copying.
- **Text growth:** centred text grows both ways and up as content is added. Left-align long
  blocks such as a Contents list, or place them clear of the header.

**17g. Script API facts that cost retries.** (22 Oct 2026)
- `skills.pages.setPageOrder([...ids])` takes a plain array. `{pageIds:[...]}` fails with
  "object is not iterable".
- `C.inspect()` needs item ids; with no arguments it returns 422.
- To list items, use `C.read({})`. It returns the whole document (about 1 MB for 50 pages); walk
  `pages[].data` for objects with `id` and `label`.
- `C.deleteItem` and edits act on the current page, so call `navigateToPage` first.
- Each call is atomic, which makes measuring safe: change things, `inspect`, then `throw` with
  the numbers in the message, and the document is rolled back.

## Rendering pipeline

**18. Kroki sends the whole diagram source to the server.** `scripts/branded/uml_beautify.py`
refuses to use the public `kroki.io` unless `KROKI_ALLOW_PUBLIC=1`. For customer architecture run
a private Kroki (`docker run -d -p 8000:8000 yuzutech/kroki`, then `KROKI_URL=http://localhost:8000`).

**19. Double underscores in PlantUML labels underline text.** `AI_Suggestion__c` renders with an
underline; escape as `AI_Suggestion~__c`.

**20. `bpmn_check.py` needs Chrome and network** (it loads bpmn-js from unpkg in headless Chrome).
Set `CHROME=` if Chrome isn't in `/Applications`.

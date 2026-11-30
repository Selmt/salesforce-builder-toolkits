# Runbook: clickable architecture set in Figma for a Salesforce project

Produces, for any SFDX project, one Figma file with:

- **A — Solution architecture**: the hub. Nested boundaries, SLDS icons, numbered routed connectors.
- **P — Prompt templates**: what each template reads, which Apex builds each input, retriever, model,
  where the result goes.
- **13 / 14** — entry points + services, and engine internals (C4 Level 3).
- **One chain view per use case**: UI → Apex → inputs/providers → template → grounding → model + guard
  → writes + audit.
- **Click-through links**: component names on A open their view; template names open P; P rows open
  the use case; every view links back.
- Optional business views (capability map, value stream, C4 L1/L2, swimlanes, ERD, security, options)
  — see `PLAYBOOK.md` §15.

Field-tested Oct 2026; time on a ~10-use-case project: about half a day. Read `GOTCHAS.md` first.

## 0. Prerequisites

- Figma MCP connected; load the `figma-use` skill before any `use_figma` call (and
  `figma-create-new-file` before `create_new_file`).
- The project's SFDX source (`force-app/main/default`).
- Pick a class prefix (for example `Acme`) and a prompt-template prefix (for example `Acme_`).

## 1. Extract the facts from code

```bash
cd <sfdx-project>
<toolkit>/scripts/sf-extract-wiring.sh <ClassPrefix> > /tmp/wiring.txt          # LWC->Apex, templates, call graph, flows, REST, agent actions, CMDT
python3 <toolkit>/scripts/sf-template-matrix.py <Template_Prefix_> --figma /tmp/rows.js   # draft rows for view P
```

Read both. Check in particular:

- metadata-instantiated classes (no callers in the graph) and `Active__c = false` rows → draw dashed;
- `EinsteinSearch:` retrievers inside templates (grounding that Apex doesn't show);
- templates without a pinned model (org default);
- the class that really runs each query (`with` vs `without sharing`) — report findings, don't hide them;
- "expression in …" lines from the matrix script: open the class and name the real source.

Anything that isn't in the code doesn't go on a live diagram. External systems that aren't
connected go outside the org boundary, dashed, labelled "potential".

## 2. Create the file

`whoami` → `create_new_file` (design) → `create_session`. Keep the file key and session id.

## 3. Build view A (hub)

Open `templates/figma/01-solution-architecture.js`. Fill `SPEC`:

1. Boundaries: org, then platform areas (Experience, Apex + automation, Einstein generative AI,
   Salesforce data, Data 360), then "Potential integrations" outside the org.
2. Cards: one per real component group, with an `ICON` key, `name`, `[type]`, one-line `desc`, `kind`.
   Card names are the link anchors later, so keep them short and unique.
3. Connectors: `from`/`to` card ids with sides; labels `<n>  verb [protocol]` in request order; add
   `via` points to route through the corridors between boundaries.

Run it in one `use_figma` call. Look at the screenshot: if a line crosses a card or a label sits on
a line, move cards, change offsets, add `via` points, or set `lx`/`ly`, then rebuild (delete the old
frame first). Note the returned frame id.

## 4. Build view P (prompt templates)

Open `templates/figma/02-prompt-template-matrix.js`. Paste `/tmp/rows.js` over `ROWS`. Fix every
`TODO`, replace expressions with real sources, keep only one row per input source, and fill
"result used by" with the consuming class and the write class. Run; note the frame id.

## 5. Build the low-level views

- 13 entry points + services and 14 engine: use `templates/figma-architecture-kit.js` (`column`,
  `comp`, `arrow`, `frame`) with columns from `/tmp/wiring.txt`.
- One chain per use case: `templates/figma/03-use-case-chain.js`, up to four views per call.

Note every frame id.

## 6. Link everything

Open `templates/figma/04-link-views.js` and fill:

- `HUB_LINKS`: card name on A → frame id (templates → P, engine → 14, services/UI → 13, indexes and
  libraries → the use case that uses them, potential systems → options view).
- `TEXT_LINKS`: in use-case views, template names → P; provider/engine classes → 14.
- `ROW_LINKS`: template → use-case view.
- `BACK_LINK_FRAMES`: every frame except A.

Run once; the result reports counts and missing ids. Re-running is safe (back links are not
duplicated).

## 7. Verify and document

- Screenshot every frame (`.screenshot()` inside `use_figma`); fix clipping, mid-word breaks (builder
  03 wraps automatically; run the zero-width-space snippet from the kit on other frames), crossings.
- Click through A → P → a use case → back, in Figma view mode.
- In the project repo, write `docs/architecture/README.md`: Figma link, "start here: A", navigation,
  view list, code facts found, review checklist (`PLAYBOOK.md` §12). Commit.

## 8. Keep it current

When the code changes, rerun step 1 and diff the outputs against the previous run; update only the
affected cards, rows and chain views, then rerun step 6 for new frames.

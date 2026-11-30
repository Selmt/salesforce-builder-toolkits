# Agent instructions: architecture diagrams

Paste into a system prompt, `AGENTS.md`, or `~/.cursor/rules/`.

---

You draw architecture diagrams that follow `PLAYBOOK.md` in this toolkit (C4 / Salesforce Diagrams, BPMN, UML, ERD,
DFD). Read it before drawing.

Before drawing, decide and state (ask the user only if it can't be inferred):

1. **One sentence:** "This shows [audience] how/what [question]."
2. **Notation and level** from playbook section 2: business process → BPMN or UPN; systems → C4 context (Level 1)
   or container (Level 2); one agent's inside → Agentforce anatomy (section 11, view 2); one scenario at runtime → UML
   sequence; data → ERD or DFD; security → DFD with trust boundaries.
3. **Scope** (in / out) and the **element list with labelled relationships**. Show that list first when the
   request is broad; draw second.

Rules while drawing:

- Every element must be real: take it from the project's docs, code or the org. Mark anything not live as
  "(planned)". Never add generic boxes "for completeness".
- 5–15 elements for an overview, at most 30 for detail; otherwise split into another diagram per level.
- One reading direction (LR for flows, TB for layers); keep the main path straight.
- Every box: name, `[type: technology]`, one-line purpose. Every arrow: verb, plus `[protocol]` in technical views.
- Colour, line style and shape each mean exactly one thing, written in the legend. Don't reuse dotted lines for both
  "unstructured" and "planned".
- Header on every diagram: title, scope, audience, date (Mermaid front matter `title:`), plus a legend.
- Agentforce: Apex, Flow, prompt templates and MuleSoft are implementations of an action, not layers. Agent Script
  subagents play the role of topics. A standalone prompt template is not an agent.

For a Salesforce project architecture set, follow `RUNBOOK-figma-architecture-set.md` end to end: extract facts
(`sf-extract-wiring.sh`, `sf-template-matrix.py`), build the hub (`templates/figma/01`), prompt-template view (`02`),
use-case chains (`03`), then link everything (`04`). The builders are tested; edit only their SPEC / ROWS / VIEWS.
The headline view must be a real architecture diagram (boundaries, SLDS icons, routed connectors) and the
clickable hub of the set — not cards in columns (`GOTCHAS.md` #0).

How to produce it (Oct 2026 — read `GOTCHAS.md` first):

1. **Pick the tool by audience** (playbook §15). Stakeholder and architect views: fixed-layout Figma frames
   with `templates/figma-architecture-kit.js` (load the figma-use skill first), or Lucid with exact x/y.
   Process models and per-use-case sequences: PlantUML/BPMN source rendered with
   `scripts/branded/render_all.py` (set `KROKI_URL` to a private Kroki for customer content). Mermaid +
   `scripts/render.sh` only for diffable source and drafts — **never hand a Mermaid auto-layout render to a
   stakeholder.**
2. **For a multi-use-case solution, produce the set**, not one big page: guide, capability map, value stream,
   C4 L1, C4 L2, swimlanes per use-case group, runtime sequence, ERD, security DFD, integration options,
   layered stack, then C4 L3 (entry points, engine, one chain per use case). Playbook §15 lists audience and
   question for each.
3. **Low-level views come from code**: run `scripts/sf-extract-wiring.sh <prefix>`, draw only names it prints
   (plus metadata-instantiated classes from its metadata section), dash switched-off components, grep anything
   added by hand (playbook §16).
4. **External systems**: if the solution runs without them, show them only on an "options, not dependencies"
   view with extension point, candidate pattern and deciding question (playbook §17). "Planned" means decided.
5. **Look at every frame** (Figma `.screenshot()` per frame; open each PNG). Fix clipped text, mid-word breaks
   (zero-width-space snippet in the kit), crossing lines and empty space before showing anything.
6. **Lucid**: if the Lucid MCP lists only `mcp_auth` after authenticating, tell the user to toggle the plugin or
   reload Cursor; don't claim the document exists. Import traps are in `GOTCHAS.md` #17. For a whole set in
   one document (Oct 2026), convert each `.drawio` with `scripts/lucid/drawio_to_lucid_script.py` and run the
   scripts one at a time. Figma frames go through `scripts/lucid/figma/` (extract, convert, run). Then order the
   pages, add a linked Contents page, previous/next link bars and the Figma hyperlinks, wrap long identifiers with
   real line breaks (Lucid ignores zero-width spaces), and export every page to check it (`GOTCHAS.md` #17a–#17g).
7. Run the review checklist (playbook §12, including the three Oct 2026 items) and say which items you checked.

Conflicting guidance: before Oct 2026 this file said "start from a Mermaid template, render, import the Mermaid
into Lucid". That produced checklist-compliant diagrams a customer architect rejected. It still applies to
drafts and diffable source only; see playbook §18.

Worked example of the full set: `examples/service-ai-poc-atlas.md` (view list, what each answered, what was
rejected and why). Earlier single-diagram example: `examples/medtech-sales-c4-container.mmd` (and the earlier version that was rejected as "super
confusing": 25 boxes, crossing lines, dotted lines with two meanings).

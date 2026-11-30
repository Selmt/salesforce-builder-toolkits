# Worked example: architecture set for a service-cloud AI POC (Oct 2026)

Anonymised. The solution: 11 AI use cases inside a Service Cloud + Field Service org (intake from
e-mail, guided case creation, customer insights, translation, qualification, safety signals,
troubleshooting, dispatch preparation, product/problem coding, completion control, case summary),
built with LWC, Apex, Prompt Builder, an Agentforce Data Library and a Data 360 search index.
Everything runs inside Salesforce; several customer systems were potential future integrations.

## Round 1 — rejected: "I don't like these types of diagrams"

Ten Mermaid files rendered with `render.sh`, imported-ready for Lucid. Every checklist item passed.

Why it failed:

- Header and legend were Mermaid nodes; the layout engine scattered them among the boxes.
- `flowchart LR` pages rendered as very wide strips with tiny text; switching to `TB` gave tall
  columns.
- Every box held name + `[type]` + purpose as three wrapped lines; no visual hierarchy.
- Four pages each tried to cover two or three use cases.
- External systems drawn as "planned (dashed)" read as commitments.

## Round 2 — accepted structure, one rework

Twelve 1600×900 Figma frames built with the kit in `templates/figma-architecture-kit.js`:
guide, capability map, value stream, C4 L1, C4 L2, three swimlane views (agent / AI lenses /
controls / evidence), runtime sequence, logical ERD, security DFD, roadmap.

Rework requested:

- "I want a diagram where I can see all layers, like UI → prompt template → search index." Added a
  layered stack view: experience → orchestration → generation (template, Trust Layer, model) →
  retrieval (retriever, search index) → source data, with controls and audit as side panels.
- "We have a solution without any help; those are potential integrations." The roadmap became an
  **options** view: standalone today; three extension points in code; per system what it adds, the
  extension point, candidate pattern, deciding question; footer "Nothing on this page is connected".

## Round 3 — low-level architecture from code

"Do we have the low-level architecture?" The repo had per-use-case sequence diagrams, but they were
design-time and had drifted: names that never existed, external calls shown live, the provider
framework built later missing.

Added 13 C4 Level 3 frames derived with `scripts/sf-extract-wiring.sh`:

- Entry points → adapters → services → background jobs (LWCs call services directly; React, flows
  and the agent go through adapters).
- Engine internals: context builder → provider factory reading custom metadata → identification
  providers (primary prompt, keyword safety net, switched-off stored-result reader) or grounding
  providers (search index, Knowledge, catalogue, rules) → prompt runner → template → Trust Layer →
  model → output guard → audit objects.
- One chain per use case: UI → Apex → inputs/providers → prompt template → grounding data →
  model + guard → writes + audit, with the write class (W0–W3) as a callout.

Code facts that only showed up because the views were derived from code: procedure grounding
lived inside one prompt template (`EinsteinSearch:` retriever), not in the Apex retriever, which was
switched off; one search index was shared by three use cases; two templates used the org default
model; one Knowledge query ran in a `without sharing` helper (logged as a finding).

The 12 old sequence diagrams were then updated to "as deployed" (never-built steps grouped as
"Not built", external calls grouped as "Potential integration (not connected)") and re-rendered
with `scripts/branded/render_all.py`.

## What to copy

- The view list and questions: `PLAYBOOK.md` §15.
- The colour meaning: green build, blue platform, amber control, grey data, dashed off/existing.
- The header band (product · notation · date / title / audience | question) and footer legend.
- The per-use-case chain columns and the write-class callout.

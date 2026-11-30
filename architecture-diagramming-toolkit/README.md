# Architecture diagramming toolkit

How to draw clear architecture diagrams with proper notations (C4 / Salesforce Diagrams, BPMN, UML, ERD, DFD), with
Agentforce-specific views, Mermaid templates that already carry a header and legend, and a render check. Built so
an AI agent picks the notation, level and scope deliberately instead of inventing "boxes and lines".

## Contents

| File | What it is |
|---|---|
| `PLAYBOOK.md` | The architecture diagramming playbook: universal rules, notation per discipline, C4, BPMN, UML, ERD, integration, deployment, security, EA, Salesforce/Agentforce views, review checklist, prompting guide, links. §15–§18 (Oct 2026): producing a complete set, low-level views from code, integration options, conflicting guidance |
| `AGENT_INSTRUCTIONS.md` | What an AI agent decides before drawing, the drawing rules, and the produce → render → review loop |
| `RUNBOOK-figma-architecture-set.md` | **Start here for a new project:** step-by-step from SFDX code to a clickable Figma architecture set (hub diagram, prompt-template view, low-level views, links) |
| `templates/figma/01-solution-architecture.js` | Builder for the hub diagram: boundaries, SLDS icon cards, connectors by card id with automatic orthogonal routing and label placement |
| `templates/figma/02-prompt-template-matrix.js` | Builder for view P: template → caller → input ← Apex ← data, retriever, model, result |
| `templates/figma/03-use-case-chain.js` | Builder for per-use-case C4 Level 3 chain views (auto word-boundary wrapping) |
| `templates/figma/04-link-views.js` | Click-through navigation: hub links, regex text links, row links, back links |
| `scripts/sf-template-matrix.py` | Drafts view P from an SFDX project (inputs, builder classes, objects read, retrievers, models); `--figma rows.js` |
| `GOTCHAS.md` | Field-tested traps: why Mermaid renders were rejected, drift, "planned" vs "potential", code-derived views, Figma, Lucid MCP, Kroki confidentiality |
| `templates/figma-architecture-kit.js` | Builder kit for the Figma MCP `use_figma`: 1600×900 frame with header/footer, component boxes, columns, arrows, SLDS colour variables, per-use-case chain view, word-boundary wrapping |
| `scripts/sf-extract-wiring.sh` | Prints the deployed wiring of an SFDX project (LWC → Apex, templates, call graph, flows, REST, agent actions, custom metadata) for C4 Level 3 views |
| `scripts/branded/` | Salesforce-branded PlantUML/BPMN pipeline: `render_all.py` (JSON config), `uml_beautify.py`, `bpmn_beautify.py`, `bpmn_check.py`, `sf_theme.puml`, `svg2png.swift` → SVG, PNG 2×, editable .drawio |
| `scripts/lucid/` | `drawio_to_lucid_script.py OUT.js "TITLE" FILE.drawio`: turns a `.drawio` page (for example from `scripts/branded/`) into a `lucid_run_script` source that adds one native Lucid page (blocks, BPMN shapes, swimlane pools, lines, text styles). Uses `drawio_to_lucid.py` for geometry. `scripts/lucid/figma/`: Figma frame → native Lucid page (`extract.js` via `use_figma`, `figma_to_lucid.py` + `builder.js`), link bars (`navbar.js`), Figma hyperlinks as page links (`page_links_body.js`), identifier wrapping (`wrap_identifiers.js`). Traps: `GOTCHAS.md` #17a–#17g |
| `examples/service-ai-poc-atlas.md` | Worked example of a full set: what was rejected twice and what was accepted |
| `templates/c4-context.mmd` | C4 Level 1: the system as one box with users and external systems |
| `templates/c4-container.mmd` | C4 Level 2 with header, type labels, labelled arrows and legend |
| `templates/agentforce-anatomy.mmd` | Agent, subagents/topics, actions (Flow, Apex, prompt template, MuleSoft), data, Trust Layer |
| `templates/agent-runtime-sequence.mmd` | UML sequence for one agent scenario at runtime |
| `scripts/render.sh` | Renders a `.mmd` to PNG (mermaid-cli via npx) to check syntax and layout |
| `examples/medtech-sales-c4-container.mmd` | Worked example: Coworker, a custom employee agent, Data Q&A, CRM, CRM Analytics, Data 360, SAP; dotted lines for unstructured data |

## Quick start

```bash
cp templates/c4-container.mmd ~/my-project/docs/architecture/overview.mmd   # fill in the placeholders
scripts/render.sh ~/my-project/docs/architecture/overview.mmd               # look at the PNG
```

Import into Lucidchart through the Lucid MCP (Mermaid import) or paste the Mermaid into Lucid's Mermaid shape. For
the official Salesforce visual style, start from the Salesforce Diagrams Lucid templates linked in the playbook.

Stakeholder deliverables are not Mermaid renders (see `GOTCHAS.md` #1). For a full architecture set
follow `PLAYBOOK.md` §15: Figma frames with the kit, branded PlantUML/BPMN for processes and
sequences, low-level views from `scripts/sf-extract-wiring.sh`.

```bash
# branded process / sequence diagrams (run from the project root)
export KROKI_URL=http://localhost:8000      # docker run -d -p 8000:8000 yuzutech/kroki
python3 <toolkit>/scripts/branded/render_all.py docs/diagrams.json
# deployed wiring for low-level views
<toolkit>/scripts/sf-extract-wiring.sh <ClassPrefix> > wiring.txt
```

## Requirements

Node.js (for `npx @mermaid-js/mermaid-cli`). Branded pipeline: Python 3, curl, xmllint, Swift (macOS,
for SVG → PNG), a Kroki endpoint, Chrome for BPMN validation. Figma: the Figma MCP with the figma-use
skill. Optional: the Lucid MCP server in Cursor.

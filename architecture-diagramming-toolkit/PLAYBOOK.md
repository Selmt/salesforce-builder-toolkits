# Architecture diagramming playbook

A shared reference for drawing clear diagrams across architecture disciplines: business, application, data, integration, infrastructure, security and enterprise architecture, with a worked Salesforce Agentforce example. Use it to pick the right notation, apply its rules, and review a diagram before sharing it.

---

## 1. The universal rules

Every good diagram, in any discipline, follows these rules.

1. **One question, one audience, one level.** Before drawing, write one sentence: *“This shows \[audience\] how/what \[question\].”* If you can’t, the diagram will sprawl.
2. **Size limits.** 5–15 elements for an overview, 20–30 at most for a detailed view. Beyond that, group things and create a second diagram.
3. **Notation is a contract.** Pick one notation and use only its shapes. Informal “boxes and lines” are fine, but then a legend is mandatory.
4. **Colour, line style and shape each mean one thing.** Never decorate. If colour carries meaning, the legend says what.
5. **One flow direction.** Left to right for processes and flows, top to bottom for hierarchies and layers. Keep the main path straight and minimise crossing lines.
6. **Label every arrow.** Use a verb (“sends invoice to”, “reads from”), plus the protocol for technical diagrams (“Places order \[HTTPS/JSON\]”).
7. **Header on every diagram.** It needs a title, scope, audience, version or date, and a legend.
8. **Split by level, then link.** Don’t zoom inside one canvas. Make a separate diagram per level and reference them from each other.
9. **Separate logical from physical.** “What talks to what” and “where it runs” are different diagrams.

---

## 2. Pick the discipline, then the diagram

| Discipline | Question it answers | Standard notation | Typical diagrams | Main audience |
| --- | --- | --- | --- | --- |
| Business architecture | Who does what, in what order? What can the business do? | BPMN 2.0, Salesforce UPN | Process map, capability map, value stream | Business, analysts |
| Application / software | What are the systems and how do they relate? | C4 model | Context, container, component | Architects, tech leads |
| Software design | How is the code structured and how does it behave? | UML | Class, sequence, state, activity | Developers |
| Data architecture | What data exists, how is it related, where does it flow? | ERD (crow’s foot), DFD | Entity relationship, data flow, lineage | Data architects, developers |
| Integration architecture | How do systems exchange data, and when? | UML sequence, integration patterns | Sequence, interface catalogue, event flow | Integration and dev teams |
| Infrastructure / deployment | Where does it run? | C4 deployment, cloud vendor icons | Deployment, network, environment | Ops, platform, security |
| Security architecture | Where is the data, who can reach it, what can go wrong? | DFD with trust boundaries | Threat model, trust boundary, access model | Security, architects |
| Enterprise architecture | How do business, apps and tech line up across the company? | ArchiMate, TOGAF | Layered views, roadmaps | CIO, EA, portfolio |

A useful rule of thumb: **business people get BPMN or C4 context; engineers get C4 container and below plus UML; security gets DFDs with trust boundaries.**

---

## 3. Business architecture: BPMN 2.0

### The four element families

| Element | Shape | Variants and meaning |
| --- | --- | --- |
| Event | Circle | Thin = start, double = intermediate (wait, timer, message), thick = end. The icon inside shows the trigger (envelope = message, clock = timer, X = error). |
| Activity | Rounded rectangle | Task = one unit of work. Subprocess (marked \[+\]) = more detail in another diagram. |
| Gateway | Diamond | **X exclusive**: exactly one path. **+ parallel**: all paths at once. **O inclusive**: one or more paths. |
| Pool / lane | Large rectangle | Pool = participant (company, customer). Lane = role or department inside a pool. |

**Flows:** a solid arrow is a *sequence flow* and stays inside a pool. A dashed arrow is a *message flow* and only goes between pools. Drawing a sequence flow across pool boundaries is the most common BPMN mistake.

### BPMN best practices

- Name tasks verb + noun: “Approve invoice”, not “Invoice approval” or “Manager”.
- Label each splitting gateway as a question (“Amount > €10k?”) and its outgoing arrows as answers.
- Close every split with a matching gateway of the same type.
- Draw the happy path in a straight line through the middle, with exceptions branching off.
- Name end events by outcome (“Order shipped”, “Order rejected”).
- Model at the right level. *Descriptive* is for business readers, *analytic* for analysts, *executable* for engines such as Camunda. Most diagrams should stay descriptive.
- If one process exceeds about 30 elements, collapse parts into subprocesses.

### Example (simplified, rendered as a flowchart)

```mermaid
flowchart LR
  s((Order received)) --> chk[Check stock] --> g{In stock?}
  g -- Yes --> pick[Pick and pack] --> ship[Ship order] --> e1(((Order shipped)))
  g -- No --> n[Notify customer] --> e2(((Order rejected)))
```

*Real BPMN, with pools, lanes and event icons, needs a BPMN-capable tool such as Lucidchart, Camunda Modeler or bpmn.io.*

### Other business views

- **Capability map:** what the business *can* do, independent of how. It’s a nested set of boxes with no arrows, and works well for portfolio and investment discussions.
- **Value stream:** the stages that deliver value to a customer, drawn left to right with five to nine stages and no decisions.
- **Salesforce UPN:** Salesforce’s simpler process notation for business analysts, using activity boxes with resources and lines. Use it when BPMN is too heavy for the audience.

---

## 4. Application and software architecture: the C4 model

C4 fixes the most common architecture diagram problem, which is mixing abstraction levels on one canvas.

| Level | Shows | Audience |
| --- | --- | --- |
| 1. System context | Your system as **one box**, plus users and external systems | Everyone |
| 2. Container | Deployable or runnable parts: web app, API, database, queue, with technology | Tech leads, architects |
| 3. Component | Major parts inside **one** container | Developers |
| 4. Code | Classes and functions, usually generated and rarely drawn by hand | Developers |

Supplementary C4 diagrams include the **system landscape** (many systems), **dynamic** (a runtime scenario) and **deployment** (infrastructure).

### C4 rules

- Every box states its **name, \[type: technology\], and a one-line purpose**, for example “Order API \[Container: Java/Spring\] Handles order placement”.
- Every arrow states its **intent and \[protocol\]**, for example “Places orders \[HTTPS/JSON\]”.
- Arrows are one-directional and show the main dependency or data direction. Avoid double-headed arrows.
- Draw component diagrams only for containers that are genuinely complex.
- Always include a legend, even when the notation seems obvious.

### Example: system context

```mermaid
flowchart LR
  cust["Customer<br/>[Person]<br/>Wants order updates"]
  agent["Service agent<br/>[Software system: Agentforce]<br/>Answers and acts on orders"]
  erp["Order management<br/>[External system: ERP]<br/>Source of order status"]
  rep["Service rep<br/>[Person]<br/>Handles escalations"]
  cust -- "Asks via web chat" --> agent
  agent -- "Looks up orders [HTTPS]" --> erp
  agent -- "Escalates case" --> rep
```

---

## 5. Software design: UML

UML has 14 diagram types. In practice, four cover almost everything.

### Class diagram (structure)

Boxes have three compartments: name, attributes and methods. Visibility is marked `+` public, `-` private, `#` protected.

| Line | Meaning |
| --- | --- |
| Plain solid line | Association (“uses / knows”) |
| Hollow diamond | Aggregation: has, but parts can exist on their own |
| Filled diamond | Composition: owns, and parts die with the whole |
| Hollow triangle, solid line | Inheritance (“is a”) |
| Hollow triangle, dashed line | Implements an interface |
| Dashed open arrow | Dependency |

Put multiplicity on the line ends: `1`, `0..*`, `1..*`.

```mermaid
classDiagram
  class Customer {
    -String name
    -String email
    +placeOrder() Order
  }
  class Order {
    -Id id
    -Status status
    +submit()
    +cancel()
  }
  class OrderLine {
    -Integer quantity
    +total() Decimal
  }
  class Product {
    -String sku
    -Decimal price
  }
  Customer "1" --> "0..*" Order : places
  Order "1" *-- "1..*" OrderLine : contains
  OrderLine "0..*" --> "1" Product : refers to
  Order <|-- PriorityOrder
```

### Sequence diagram (behaviour over time)

Participants go across the top, with lifelines running down. A solid arrow is a call and a dashed arrow is a return. Boxed fragments show logic: `alt` (if/else), `opt` (if), `loop`, `par` (parallel). This is the best diagram for an API flow, an auth handshake, or an AI agent’s runtime (see section 11).

### State machine (lifecycle)

Use it for anything with a status field. Transitions are labelled `event [guard] / action`.

```mermaid
stateDiagram-v2
  [*] --> Draft
  Draft --> Submitted : submit
  Submitted --> Approved : approve
  Submitted --> Rejected : reject
  Approved --> Shipped : ship
  Shipped --> [*]
  Rejected --> [*]
```

### Activity diagram

This is UML’s flowchart. Use it for algorithmic or system logic. For business processes with roles, use BPMN instead.

---

## 6. Data architecture

### Entity relationship diagram (ERD)

Use crow’s foot notation. The end symbols read as: `||` exactly one, `o|` zero or one, `|{` one or more, `o{` zero or more.

```mermaid
erDiagram
  ACCOUNT ||--o{ CONTACT : has
  ACCOUNT ||--o{ ORDER : places
  ORDER ||--|{ ORDER_ITEM : contains
  PRODUCT ||--o{ ORDER_ITEM : "appears in"
```

### Data best practices

- Separate the **conceptual** model (business entities, no attributes), the **logical** model (attributes and keys) and the **physical** model (tables, types, indexes).
- On Salesforce, show standard and custom objects differently, mark lookup vs master-detail relationships, and include only the objects relevant to the question.
- Use a **data flow diagram** to show where data moves between systems, and a **lineage** diagram for where a reported number comes from.
- Mark the system of record for each key entity.

---

## 7. Integration architecture

- Use **sequence diagrams** for request/response flows, and an **event flow** (producer → channel → consumers) for asynchronous messaging.
- Visually distinguish synchronous (solid arrow, “waits for reply”) from asynchronous (open arrowhead or a queue in between).
- Every interface line states the **protocol, the data and the direction**, for example “Order created event \[Platform Event\]”.
- Keep an **interface catalogue** (a table, not a diagram) for the details: source, target, frequency, volume, error handling and owner.
- Name the integration pattern where it helps: request/reply, fire-and-forget, batch, publish/subscribe, or remote call-in.

---

## 8. Infrastructure and deployment

- Draw this separately from logical views. The deployment view answers “where does it run?”, not “what does it do?”.
- Use **official vendor icons** (AWS, Azure, GCP, Salesforce) only here. They add noise in logical diagrams.
- Use nested boundaries: region → network or VPC → subnet → node or service.
- Show environments (dev, test, prod) as separate diagrams or clearly separated groups, not mixed together.
- Label network paths with ports and protocols, and mark the ingress and egress points.

---

## 9. Security architecture

- Base threat models on a **data flow diagram with trust boundaries**: dashed boxes around everything that shares a level of trust.
- Every arrow that crosses a trust boundary is a place to ask “what could go wrong here?” A common framework for this is STRIDE: spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege.
- Label data flows with the **classification** of the data they carry (public, internal, confidential, PII).
- Show where authentication and authorisation happen, and where secrets live.

```mermaid
flowchart LR
  subgraph Internet["Internet (untrusted)"]
    user[Customer browser]
  end
  subgraph SF["Salesforce trust boundary"]
    site[Experience Cloud site] --> agent[Agent]
    agent --> trust[Einstein Trust Layer]
  end
  subgraph Partner["Partner network"]
    erp[(ERP)]
  end
  user -- "HTTPS, chat text (PII)" --> site
  agent -- "API via MuleSoft, order IDs" --> erp
```

---

## 10. Enterprise architecture

- **ArchiMate** is the formal EA language. It has three core layers (business, application, technology) plus strategy, motivation and implementation views. It’s powerful but heavy, so use it when the audience knows it or a tool enforces it.
- **TOGAF** is a method for producing architecture, not a diagram notation. Its domains match the disciplines in this playbook (business, data, application, technology).
- For most stakeholder conversations, a C4 system landscape plus a capability map communicates more than a full ArchiMate model.

---

## 11. Salesforce and Agentforce

### Use Salesforce Diagrams

Salesforce Diagrams is Salesforce’s official diagramming standard. It follows the C4 approach with four levels, a header on every diagram, left-to-right and top-to-bottom reading, and tight scoping. Its templates open directly in Lucidchart. Use **Salesforce Diagrams** for system views and **UPN** for business process mapping.

### The key Agentforce insight

**Apex, Flow, prompt templates and MuleSoft APIs are not layers. They are four ways to implement one thing, an *action*.** An agent has *topics* (what it handles), each topic has *instructions* and *actions*, and the **Atlas reasoning engine** classifies each request to a topic, picks actions, runs them and evaluates the result. Every LLM call passes through the **Einstein Trust Layer**.

Drawing these as peers on one canvas is why Agentforce diagrams get messy. Use three diagrams instead.

**View 1, big picture (Level 1, for stakeholders):** see the C4 context example in section 4. The agent is one box, with no topics or code.

**View 2, agent anatomy (Level 2, for admins and architects):**

```mermaid
flowchart TB
  ch["Channels: web chat, Experience Cloud"] --> ag["Agent + Atlas reasoning engine<br/>classify, plan, act, evaluate"]
  ag --> t1["Topic: order status<br/>instructions + actions"]
  ag --> t2["Topic: returns<br/>instructions + actions"]
  ag --> t3["Topic: billing<br/>instructions + actions"]
  subgraph Actions["Each action is implemented as one of"]
    f[Flow]
    ap[Apex]
    pt[Prompt template]
    ms[MuleSoft API]
  end
  t1 --> Actions
  t2 --> Actions
  t3 --> Actions
  Actions --> data["Salesforce data + Data Cloud<br/>records, grounding"]
  Actions --> trust["Einstein Trust Layer → LLM<br/>masking, toxicity checks, zero retention"]
  classDef config fill:#EEEDFE,stroke:#534AB7,color:#3C3489
  classDef build fill:#E1F5EE,stroke:#0F6E56,color:#085041
  class ag,t1,t2,t3 config
  class f,ap,pt,ms build
```

*Legend: purple is what you configure, teal is what you build, uncoloured is the platform.*

**View 3, runtime (Level 3, for developers):**

```mermaid
sequenceDiagram
  actor C as Customer
  participant Ch as Channel
  participant A as Atlas engine
  participant Act as Action (Apex or Flow)
  participant P as Prompt template
  participant T as Trust Layer
  participant L as LLM
  C->>Ch: Where is my order?
  Ch->>A: Request + context
  Note over A: Classify request to the order status topic
  A->>Act: Run Get Order Status
  Act-->>A: Order data
  A->>P: Draft reply with order data
  P->>T: Grounded prompt
  T->>L: Masked prompt
  L-->>T: Response
  T-->>P: Checked response
  P-->>A: Draft text
  alt In scope
    A->>Ch: Answer
  else Out of scope
    A->>Ch: Escalate to a service rep
  end
  Ch->>C: Reply
```

One more distinction for the legend: a prompt template used on its own (for example, called from a Flow) is a single-turn generation, **not an agent**. It belongs outside the agent box.

---

## 12. Review checklist

Run this before sharing any diagram.

- [ ] The title, scope, audience and version are on the diagram.
- [ ] It answers one question for one audience at one level.
- [ ] One notation is used, and there’s a legend.
- [ ] Every box has a name (plus type and technology for technical views).
- [ ] Every arrow has a label (plus protocol for technical views).
- [ ] Colours, line styles and shapes each mean exactly one thing.
- [ ] There’s one reading direction, the happy path is straight, and lines rarely cross.
- [ ] It stays within the size limit: 15 elements for overviews, 30 for detail.
- [ ] Logical and physical concerns aren’t mixed.
- [ ] Someone outside the team could explain it back without help.
- [ ] The header says whether it is a target design or as deployed; low-level names were grepped in the code.
- [ ] External systems are labelled live, planned (committed) or potential (option) — and only live ones have solid arrows.
- [ ] It was built with fixed layout for stakeholders (Figma / Lucid / branded pipeline), not an auto-layout Mermaid render (§15).

---

## 13. Prompting an AI to draw diagrams

AI tools produce messy diagrams when they choose the notation, level and scope themselves. Decide those yourself and say them explicitly. Ask for the element list first and the drawing second.

> Make a **\[C4 container / BPMN / UML sequence\]** diagram of **\[subject\]** for **\[audience\]**. Scope: **\[what’s in, what’s out\]**. Maximum **\[10\]** elements, **\[left to right\]**. First list the elements and relationships with labels, then draw it. Every arrow needs a verb \[and protocol\]. Use only \[notation\] shapes and include a legend. Follow Salesforce Diagrams conventions (Level \[1–4\]).

Text-based notations such as Mermaid and PlantUML make AI output more consistent, because the syntax constrains what can be drawn. Lucid, draw.io and most wiki tools can import them.

---

## 14. Further reading

| Topic | Link |
| --- | --- |
| Salesforce Diagrams framework | [https://architect.salesforce.com/diagrams/framework/overview](https://architect.salesforce.com/diagrams/framework/overview) |
| Salesforce Diagrams examples (Lucid templates) | [https://architect.salesforce.com/diagrams/framework/docs-implementation](https://architect.salesforce.com/diagrams/framework/docs-implementation) |
| Agentforce guide: reasoning, topics, actions | [https://www.salesforce.com/agentforce/guide/](https://www.salesforce.com/agentforce/guide/) |
| Building effective Agentforce agents | [https://admin.salesforce.com/blog/2024/build-effective-agentforce-agents-for-high-impact-automation](https://admin.salesforce.com/blog/2024/build-effective-agentforce-agents-for-high-impact-automation) |
| C4 model (official) | [https://c4model.com](https://c4model.com) |
| C4 notation and review checklist | [https://c4model.com/diagrams/notation](https://c4model.com/diagrams/notation) |
| BPMN symbol reference | [https://camunda.com/bpmn/reference/](https://camunda.com/bpmn/reference/) |
| BPMN 2.0 specification (OMG) | [https://www.omg.org/spec/BPMN/2.0/](https://www.omg.org/spec/BPMN/2.0/) |
| UML reference by diagram type | [https://www.uml-diagrams.org/](https://www.uml-diagrams.org/) |
| UML specification (OMG) | [https://www.omg.org/spec/UML/](https://www.omg.org/spec/UML/) |
| Threat modeling (OWASP) | [https://owasp.org/www-community/Threat_Modeling](https://owasp.org/www-community/Threat_Modeling) |
| Architecture decision records | [https://adr.github.io/](https://adr.github.io/) |

---

## 15. Producing a complete architecture set (field-tested, Oct 2026)

Sections 1–14 say how to draw one good diagram. This section says how to produce the **set** a
customer architect accepts for a multi-use-case Salesforce solution. It comes from a set that was
rejected twice (auto-layout Mermaid, then dense pages) before this structure was accepted; the
traps are in `GOTCHAS.md`.

### Pick the tool by audience, not by convenience

| Output | Tool | Why |
|---|---|---|
| Stakeholder and architect views (capability map, value stream, C4 L1/L2, swimlanes, security, options) | **Figma** frames built with `templates/figma-architecture-kit.js`, or **Lucid** with exact x/y | Fixed layout, SLDS colours bound as variables, readable at slide size |
| Low-level component views (C4 L3) | Figma (same kit, `chainView`) | Many named components; needs controlled columns and wrapping |
| Process models and developer sequences per use case | PlantUML / BPMN source + `scripts/branded/render_all.py` | Diffable source, Salesforce-branded SVG/PNG/drawio |
| Quick source for review or version control | Mermaid + `scripts/render.sh` | Diffable; **never** the stakeholder deliverable |

### The view set (one question per view, 1600×900 frames)

| # | View | Notation | Audience | Question |
|---|---|---|---|---|
| A | **Solution architecture (build first)** | Salesforce Diagrams style: nested boundaries, SLDS icons, numbered routed connectors | Everyone technical | How does one request run through the platform, and what is outside it? |
| P | Prompt templates | Table | Developers | What does each template read, which Apex builds each input, which retriever and model, where does the result go? |
| 00 | Project guide | Reading map | All | How do I read this set? Which views answer my question? |
| 01 | Capability map | Capability map | Business | What can the solution do across the lifecycle? |
| 02 | Lifecycle | Value stream | Operations | Where does AI assist and where does the person decide? |
| 03 | System context | C4 L1 | Business + architects | Who uses it and which live systems does it depend on? |
| 04 | Runtime | C4 L2 | Architects | Which containers collaborate? |
| 05–07 | Use-case groups | Swimlanes (agent / AI / controls / evidence) | Product, quality | How is each group of use cases controlled? |
| 08 | One request at runtime | UML sequence | Developers | What happens from request to audited result? |
| 09 | Audit model | Logical ERD | Data, quality | What is stored to trace a recommendation? |
| 10 | Trust boundaries | Security DFD | Security | Where does confidential data cross boundaries; which controls apply? |
| 11 | Integration options | Option map | Architecture, product | If we connect system X later, where does it plug in and what decides it? |
| 12 | Layered stack | C4 layered view | Architects | UI → orchestration → prompt template → model, and prompt → retriever → search index → source documents |
| 13 | Entry points and services | C4 L3 | Developers | Which component receives each request? |
| 14 | Engine internals | C4 L3 | Developers | Which classes, metadata, templates and indexes run for one request? |
| 15+ | Per use case: interaction flow + prompt anatomy (§17a) | C4 dynamic overlay on A; component-level anatomy | Developers, architects | How does one request run? What does the prompt read, how is the answer checked and decided, what is written? |

Rules that made the difference:

- **Make view A the hub.** Underlined component names link (Figma NODE hyperlinks) to their
  drill-down view; every view links back to A. Readers navigate the set by clicking, not by
  scrolling a canvas.
- **Header, not node.** Title, audience | question, notation, date sit in a fixed header band; the
  legend sits in the footer. Never let a layout engine place them.
- **Short boxes.** Name (bold), `[type]` (small), one-line purpose. Detail goes one level down.
- **One colour meaning across the set:** green = what the project built, blue = Salesforce platform,
  amber = human or deterministic control, grey = data / index, dashed = built but switched off or
  existing system not part of the build.
- **State write rules on every use-case view** (for AI solutions: W0 display, W1 auto-fill allow-list,
  W2 confirm-then-write, W3 never written by AI) as a callout under the chain.
- **Confidence semantics:** if the solution stores a model self-rating, say on the audit and runtime
  views what it controls (review routing, preselection) and that it is not a calibrated probability.

## 16. Low-level views from code, not from memory

1. Run `scripts/sf-extract-wiring.sh <prefix>` from the SFDX root. It prints LWC → Apex methods,
   prompt templates (model, `EinsteinSearch:` retrievers, inputs), the Apex call graph with sharing
   declarations, flows → invocables, REST resources, Agent Script actions and custom metadata rows.
2. Read the custom metadata rows with the call graph: classes instantiated from metadata have no
   callers in the graph (`GOTCHAS.md` #7). Inactive rows are drawn dashed.
3. Look for grounding inside templates (`EinsteinSearch:`) as well as in Apex providers.
4. Build view 13 (entry points → adapters → services → jobs), view 14 (engine) and one chain per use
   case. Draw only names from the extract; grep any name you add by hand.
5. Note findings you hit while drawing (for example a `without sharing` query path) in the project's
   backlog — diagrams are a good contradiction detector.
6. When design-time sequence diagrams exist, update them to "as deployed": replace names that don't
   exist, move never-built steps into a `group Not built (future option)`, and wrap unconnected
   external calls in `group Potential integration (not connected)`.

## 17. Integration options, not roadmaps

When the solution works without external systems, the integration view must not look like a plan:

- Left panel: "Today — standalone" plus the **extension points** that exist in code (for example an
  identification-provider interface, a retrieval-provider interface, a not-yet-built hand-off).
- Table per system: what it could add · extension point · candidate pattern (Apex callout via Named
  Credential, push-back into the org, Data 360 ingestion, MCP, A2A, BYOLLM) · the open question that
  decides it.
- Footer: "Nothing on this page is connected." Mark systems "planned" only when there is a decision.

## 17a. Per-use-case views: interaction flow + prompt anatomy (researched Oct 2026)

The 7-column "UI → Apex → … → writes" chain was replaced: it forces every use case into the same
buckets, shows no real connections and hides what each prompt reads. Two views per use case work
better, each answering a different question:

**1. Interaction flow (C4 dynamic, container level)** — "how does one request run?"

- Overlay the flow on the hub diagram A: same elements, unused ones faded, the use case's route in an
  accent colour, numbered in order. No new boxes (C4: the static model is the source of truth).
- **One level only**: container-level labels ("Run the lens", "Find similar items"); class names belong
  in the anatomy view. Mixing levels was the main fault of the first prototype.
- 5–15 steps; solid = call, dashed = response or async; only the failure path that matters.
- Header states the **trigger and the end** ("Starts when …, ends when …") and timing if measured.
- Step list beside the diagram, IcePanel-Flows style: Introduction → numbered Steps → Alternate paths
  (OR) / Parallel paths (AND) → Conclusion (outcome and measured quality).

**2. Prompt anatomy (component level)** — "what does this prompt read, and what happens to the answer?"

- Left, one row per input: data source → Apex that builds it → prompt input → **the template block
  that uses it**. Draw the template as its real sections (role, untrusted-data rule, context blocks,
  decision rules, output rules, JSON schema), the way RAG prompt guidance structures prompts.
- Retrievers inside the template are a row with "no Apex". Declared-but-unused inputs are dashed.
- Right, top to bottom: model → output → guard → comparator/decision → audit → UI → person → write.
- Beside each step, its rule in a note (DMN-style annotation): retry, output keys, failure paths,
  what is saved, what the user sees, what confidence controls, the write. Put decision logic in a
  **decision table** next to the decision component (DMN: separate logic from flow).
- A separate lane for the **indexing flow** that runs ahead of time (sources → library / stream →
  index): RAG guidance draws ingestion and runtime as two flows.
- Under the template, providers that run in parallel in the same request.

Verify every behavioural claim in the notes against the code before drawing (retry count, sharing vs
user mode, which fields are written, what the UI shows). In the first build two claims were wrong.

Sources: [C4 dynamic diagram](https://c4model.com/diagrams/dynamic) •
[Archyl C4 dynamic guide](https://www.archyl.com/blog/c4-dynamic-diagram-guide) •
[IcePanel Flows](https://docs.icepanel.io/visual-storytelling/flows) •
[Salesforce Diagrams: diagram types](https://architect.salesforce.com/docs/architect/reference-diagrams/guide/introduction.html) •
[Azure RAG solution design](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/rag/rag-solution-design-and-evaluation-guide) •
[Azure RAG prompt engineering](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/rag/rag-prompt-engineering) •
[DMN 1.5 (OMG)](https://www.omg.org/spec/DMN/1.5/PDF). Retrieved 21 Oct 2026.

## 18. Conflicting guidance

| Source | Position |
|---|---|
| This toolkit, Oct 2026 (earlier) — **superseded for stakeholder output** | Start from a Mermaid template, render with `render.sh`, import the Mermaid into Lucid; the review checklist is the quality bar. |
| Field use, 21 Oct 2026 — newer, customer-reviewed | Mermaid renders were rejected as deliverables. Build stakeholder views as fixed-layout frames (Figma kit or Lucid exact x/y), use the branded PlantUML/BPMN pipeline for process and sequence diagrams, derive low-level views from code (§15–§17). |

**Recommendation:** keep Mermaid for diffable source, quick drafts and simple developer sequences,
and keep the checklist as a minimum. Don't hand a Mermaid auto-layout render to a stakeholder.
The Lucid Mermaid import is still useful when a Lucid copy of an *already good* layout is needed and
the Lucid MCP exposes its create tools (`GOTCHAS.md` #16–#17).
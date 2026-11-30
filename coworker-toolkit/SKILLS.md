# Coworker skills (AI Skills): create by API, publish, activate

Skills are reusable instructions that Coworker runs by name: the user types `/` in the Coworker chat and picks
one, or Coworker picks it by intent. Proven on 8 November 2026 in a medtech sandbox and on 9 November 2026 in a
retail production org (four skills created, published and activated).

## What works and what doesn't (checked 2026-11-09)

| Route | Works? | Detail |
|---|---|---|
| Connect REST `POST /services/data/v68.0/einstein/ai-skills` | **Yes** | Creates the skill and version 1. Use API **68**: the same path on v66 answers `NOT_FOUND` |
| `GET /services/data/v68.0/einstein/ai-skills` | Yes | Lists the skills the running user can see (system skills included) |
| `POST .../einstein/ai-skills/<developerName>/versions` | **Don't rely on it** | Returns a new version number, but version reads show no description and never return content, so the result can't be verified (medtech org 2026-11-08, retail org 2026-11-09). To change a skill: `sf data delete record -s AiSkill -i <id>`, then create it again (the API name gets a `_2` suffix; the label stays) |
| `GET .../einstein/ai-skills/<developerName>` | Yes | Returns the stored `SKILL.md` (front matter + instructions): use it to verify what you created |
| `sf data update record -s AiSkillVersion ... Status=Published` | Yes | Publishes a version |
| Activate | **Skill Builder only** | Setting `AiSkill.Status = Active` by API returns success and changes nothing. App Launcher → AI Skills → open the skill → Activate |
| **Use the skill in Coworker** | **Only if scoped to Coworker** | A skill created by the Connect API has `AiSkill.PrimaryAgent` = null: it is listed as Published and Active, but Coworker can't load it ("Listing skills 0 results … belongs to a different agent context"), and `/` shows only "Create skill". `PrimaryAgent` can't be updated and the create body rejects agent fields (`Unrecognized field`). Fix: create it in Coworker itself (Skills → New, paste name, description and instructions, click **Confirm** on the proposal card) or in Skill Builder with Details → Agent availability = Coworker. Result: `PrimaryAgent = SearchAgent`, active at once, text stored word for word (retail org 2026-11-09; Skills product team, Salesforce support, 2026-11). Then delete the unscoped copy |
| sObject insert on `AiSkill` / `AiSkillVersion` | No | `createable = false`, even with AI Skill Manager |
| Metadata or Tooling API | No | `Skill` and `SkillType` are Omni-Channel routing skills, not AI Skills |
| Headless 360 MCP | No | No recipe for AI Skills; its "skill" results are Omni routing skills and Agent Script authoring |

Before saying "there is no API", probe with **API 68** and read this table. A `NOT_FOUND` on an older version
proves nothing.

## Access

| Who | Permission set | Licence (assign first) |
|---|---|---|
| Creates, edits and runs **their own** skills | AI Skill User (`EinsteinGPTSkillUser`, "Use AI Skills") | Einstein AI Skills (`EinsteinGPTAiSkillsUserPsl`) |
| Manages and distributes **anyone's** skills ("Distribute My Skills") | AI Skill Manager (`EinsteinGPTSkillManager`) | Einstein AI Skills Manager (`EinsteinGPTAiSkillsManagerPsl`) |

Coworker users get skill-user access through the Coworker permission set (`AISearchUser`), and that access
includes **creating** skills: there is no run-only permission in GA, and creation cannot be blocked, not even by
muting the permission in a permission set group (engineering, 2026-11-02; support,
2026-11-05). Skill
Manager must be granted explicitly; use it to review and clean up user-created skills. Sharing uses `AiSkill` /
`AiSkillShare`: any owner can share with any group, and admins can't restrict it (2026-11-04). Skills went GA on 19 October 2026 with a
phased rollout; if the skills menu is missing in Coworker, post the org ID and instance in a support case.

```bash
sf org assign permsetlicense -n EinsteinGPTAiSkillsManagerPsl -b <username> -o <org>
sf org assign permsetlicense -n EinsteinGPTAiSkillsUserPsl -b <username> -o <org>
sf org assign permset -n EinsteinGPTSkillManager -b <username> -o <org>
sf org assign permset -n EinsteinGPTSkillUser -b <username> -o <org>
```

## Create

**For Coworker, create the skill inside Coworker** (the API route below gives a skill Coworker can't load):

```bash
python3 templates/scripts/coworker_create_skill.py -o <org> --label "My Skill" \
  --description "Use to ..." --content my_skill.md
sf data query -o <org> -q "SELECT Name, ApiName, PrimaryAgent FROM AiSkill ORDER BY CreatedDate DESC LIMIT 3"
```

`PrimaryAgent = SearchAgent` means it is scoped to Coworker; it is active at once. To change one, delete the record
and run the script again. The API route stays useful to read skills back and for skills meant for other agents.
Templates for a campaign flow: `../mc-next-toolkit/templates/coworker-skills/`.

### Connect API (not scoped to Coworker)

Body fields: `developerName` (required), `label`, `description`, `content` (the instructions, plain Markdown, no
front matter).

- **`description` is cut at 255 characters** without an error. Coworker reads it to decide when to use the
  skill: start with "Use to …" and name the outcome and the objects.
- `&` in the description is stored HTML-escaped (`&amp;`); avoid it.
- The skill is created **Inactive**, version 1 **Draft**, visibility Private.

```bash
python3 templates/scripts/create_coworker_skill.py -o <org> --name My_Skill --label "My Skill" \
  --description "Use to ..." --content my_skill.md --definitions shared_definitions.md          # dry run
python3 templates/scripts/create_coworker_skill.py ... --apply --publish
```

Then activate in Skill Builder and read back:

```bash
sf data query -o <org> -q "SELECT ApiName, Status, ActiveVersion FROM AiSkill WHERE ApiName = 'My_Skill'"
```

`Status = Active` and a non-null `ActiveVersion` mean it is live.

## Test Coworker headlessly

`python3 templates/scripts/coworker_chat.py -o <org> --tag run1 "prompt" "follow-up"` sends prompts in one chat and
prints the answers. Run one instance per org at a time. How it works (same approach as Coworker engineering): log in with `sf org open -o <org> --url-only --json -p
/lightning/page/home`, open the page in headless Chromium, wait about 20 s, click the **Ask** button, type into the
last `[contenteditable='true']` and press Enter. Poll `main` every 10 s and stop only when the text is stable and
doesn't end in "Thinking", "Delegated:" or "Generating" (hand-offs take 1–2 minutes). Proposal cards (create skill,
segment) need a click on **Confirm**; typing "yes" doesn't save. For the steps behind an answer, query
`ssot__AiAgentInteractionStep__dlm` (use_skill, delegate_to_agent).

## Where skills run

- Only in the Coworker chat, when called with `/` or chosen by intent. Global (always-on) skills don't exist
  yet.
- The Enterprise Knowledge / Agentforce Answers panel **ignores** skills (medtech org, 2026-11-08: answers
  unchanged with an active skill).

## Writing skills that drive the other agents

Coworker hands off to specialist agents reliably only when the agent is named (`GOTCHAS.md`). A skill fixes that:

- **Name the agent in every step**: "Ask the Data Q&A agent: …", "Hand off to the Campaign Creation Agent: …".
- **Don't duplicate business definitions that the agents already read.** If the org has Data 360 semantic
  enrichments, Data Q&A reads them: the skill passes the user's words and says the rules are there; a second copy
  in the skill drifts (2026-11-09). **The Data 360 Marketing Agent reads them only partly** (2026-11-09, retail
  org): with statements written for SQL on the loyalty objects it asked which field means "employee tier",
  "staff-shop purchase" and the date, and picked a different segment object than the skill said. After two
  always-include statements scoped to the segment object (Individual) it kept the right object and stopped asking
  about the tier, but still asked about the purchase and date attributes. Scope segment rules to the segment-on
  object and test with a headless run.
- **Route data questions with a skill** when the org has both a semantic-model analyst agent and Data Q&A: send
  standard model measures and breakdowns to the analyst (fixed definitions), and period comparisons, fields outside
  the model (country, consent, segments) and "show the SQL" to Data Q&A. One agent per question; never merge their
  numbers. Tested 2026-11-09: Coworker followed the routing both ways. Put in the skill only what no enrichment holds:
  the flow, which agent does which step, Marketing Cloud choices such as "segment on Individual", and guardrails.
  Without enrichments, add the definitions to the enrichments first (`../data360-semantic-enrichments-toolkit/`).
- **State the guardrails for the use case, not by default "read only"**: an end-to-end demo needs the skill to
  create segments and save briefs and campaigns when asked. Ask for a go only before publishing a segment,
  activating a journey or sending (2026-11-09: a read-only rule blocked an end-to-end demo).
- **When a rule is missing, fix it where the agents read it**: an agent that invents a field or value (for example a
  journal subtype used as a journal type, or an empty date field) needs a semantic enrichment, not a longer skill.
- **Ask for inputs**: list them at the top; tell the skill to ask once for a missing one.
- **Composite skills**: a skill can call other skills by their label ("Run the skill 'Campaign Review'"); create
  the parts first. Make it wait for "continue" between steps so a demo can be paced.

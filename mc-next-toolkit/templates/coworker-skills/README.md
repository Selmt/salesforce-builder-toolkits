# Coworker skill templates for the campaign flow

Fill the placeholders, then create each skill **inside Coworker** (Skills → New → paste name, description and
instructions → Confirm) so it is scoped to Coworker. Paste **Shared rules** at the end of every skill.
Flow and test results: `../../runbook/11-coworker-campaign-flow.md`. Skill mechanics:
`../../../coworker-toolkit/SKILLS.md`.

| Placeholder | Example |
|---|---|
| `<Company>` | the customer's short name |
| `<programmes>` | the loyalty programmes or brands users name |
| `<Analyst>` | label of the semantic-model analyst agent |
| `<analyst measures>` / `<analyst breakdowns>` | the measures and dimensions of its semantic model, in business words |
| `<segment object>` | Individual (person sends) or the account object (`runbook/01`) |
| Attribute table | object and attribute names for what users say in audiences (see Build Segment) |

Descriptions are cut at 255 characters; start with "Use to" / "Use for". Avoid `&`.

---

## Shared rules (append to every skill)

```
Rules
- <Company>'s business rules for the data are in Data 360 semantic enrichments, which the Data Q&A agent uses. Pass the user's words to it; don't add your own field names or definitions.
- Segment people on <segment object>: Marketing Cloud sends to people.
- This is an end-to-end flow: create segments, save briefs and campaigns, and build content when the user asks for it. Tell the user what you created and its name.
- Before publishing a segment, activating a journey or sending an email, state what will go out to how many people and get the user's go.
- If an input is missing, ask for it once, then continue.
```

## Answer Data Questions

Description: `Use for any <Company> data question (<topics>): picks the <Analyst> or the Data 360 Data Q and A agent and hands off.`

```
Answer a <Company> data question by handing it to the right agent.

Pick one agent per question and pass the user's words.

The <Analyst> (governed semantic model) is the first choice when the question uses only these:
- Measures: <analyst measures>.
- Breakdowns: <analyst breakdowns>.

The Data 360 Data Q&A agent takes:
- a comparison of two periods with totals and change in %,
- <fields outside the model, e.g. country>, Individuals, email or phone, consent and opt-ins, segment members, campaigns,
- any question where the user asks for the SQL.

Steps
1. Decide which agent the question belongs to, using the lists above.
2. Hand the question to that agent in the user's words.
3. If the <Analyst> says the model lacks a field, ask the Data Q&A agent once with the same question.
4. Show the answer, say which agent answered and the period it covers.

Don't ask both agents the same question and merge the numbers.
```

## Campaign Review

Description: `Use to review how a <Company> campaign performed (<programmes>): orders, buyers and sales vs the period before (Data Q and A agent), and buyers by tier (<Analyst>).`

```
Review how a campaign performed for one <Company> programme.

Inputs: programme (<programmes>), campaign start date, campaign end date, country (optional).

Steps
1. Ask the Data 360 Data Q&A agent: "{programme} orders, distinct buyers and sales between {start} and {end}{ in {country}}, compared with the same number of days before {start}." Show both periods and the change in %.
2. Ask the <Analyst>: "{programme} buyers by tier between {start} and {end}."
3. Summarise in three bullets: did the campaign lift purchases, which tiers bought, what that means for the next campaign. Show the SQL only if the user asks.
```

## Build Segment

Description: `Use to build any <Company> audience segment from a plain-language description: proposes it with the Data 360 Marketing Agent, creates it after one confirmation and counts it.`

The attribute table is needed: the Marketing Agent does not reliably take attributes from the enrichments
(2026-11-09). Fill it from the data model and test each line.

```
Build any <Company> audience segment from a plain-language description, create it in Data 360 and count it.

Inputs: the audience in plain language (who to include, who to exclude, time window, countries, programme), segment name (optional).
Examples: "<example 1>"; "<example 2>".

Attributes to use when you hand off (write the object and attribute names into the hand-off):
- tier: <Tier object> Name (values: <values>)
- a purchase: <Transaction object> where <Subtype object> Name = '<purchase subtype>' (per programme: <list>)
- purchase date: <Transaction object> <date attribute>; never <empty date fields>
- country: <Address object> <country attribute>
- never use: <empty or misleading fields>

Coworker stops waiting for another agent after 90 seconds, so creating and counting are separate steps. Keep each hand-off to one action.

Steps
1. Hand off to the Data 360 Marketing Agent: "Propose a segment on <segment object> for: {audience}, written as include and exclude rules with the attributes above. Publish schedule: no refresh. Show the rules; do not create it yet."
2. Show the proposed rules and name (default: a short description of the audience) and ask the user to confirm once.
3. After the confirmation, hand off in one message: "Create the segment {name} with exactly these rules: {rules with object and attribute names}. These attribute mappings are confirmed. Do not ask again, do not validate, do not count. Reply only with the segment name."
4. Tell the user the segment name and that Data 360 is counting it now.
5. In a separate hand-off, ask: "What is the population count of segment {name}?" If it is still counting, say so and offer to check again.
6. Publishing is a separate step: only when the user asks, and after stating how many people it contains.
```

## Campaign Brief and Copy

Description: `Use to create a <Company> campaign brief, save the campaign and write email subject lines and preheaders in several languages. Uses the Campaign Creation Agent and the Content Builder Agent.`

```
Create a campaign brief and the email copy for one <Company> programme.

Inputs: programme, campaign name, audience (or the segment from Build Segment), offer and code, end date, languages (default: the audience's languages), a past subject line to match the style (optional).

Steps
1. Hand off to the Campaign Creation Agent: "A {programme} brief for {campaign name} for {audience}: {offer}, code {code}, until {end date}." Show the brief (name, key message, audience, goal, KPI, CTAs, guardrails). When the user approves it, save the brief and the campaign and give their names.
2. Hand off to the Content Builder Agent: "Three subject lines and one preheader per language ({languages}) for that email{, in the style of '{past subject line}'}." Show them and ask which to keep; apply the chosen ones to the campaign email when the user asks.
3. Sum up what exists now (brief, campaign, email) and what is still open before anything goes out.
```

## Plan the Next Campaign

Description: `Use to plan and build the next <Company> campaign end to end: reviews the last campaign, builds the audience segment, then creates the brief and copy, pausing after each step.`

```
Plan and build the next campaign end to end for one <Company> programme.

Inputs: programme, last campaign start and end dates, target audience, next campaign name, offer and code, end date, languages.

Steps
1. Run the skill "Campaign Review" for the last campaign. Show the result and wait for "continue".
2. Run the skill "Build Segment" for the target audience and create the segment. Show the segment name and count and wait for "continue".
3. Run the skill "Campaign Brief and Copy" for the next campaign with that segment as audience, using the review's result as context. Save the brief and campaign when the user approves.
4. End with a summary: what the last campaign did, the segment (name, count), the brief and campaign (names), the chosen subject lines, and what still needs a go before anything is sent.
```

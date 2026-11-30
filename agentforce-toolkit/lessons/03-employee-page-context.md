# 03. Employee agent page context and record links

Found: Oct 2026, employee agent in the Lightning Experience Agentforce panel.

## Rule

- Declare page context as plain external variables: `currentRecordId`, `currentObjectApiName` and
  `currentPageType`, each `mutable string = ""` with `visibility: "External"`. Linked sources
  (`@MessagingSession...`) exist only for messaging and voice sessions.
- Copy the page record into your own variable with a deterministic `if … run … set`, so "this account"
  works on any page without the model having to decide.
- Don't require `currentPageType == "record"` in that condition. In the Service Console it didn't
  match on an open Case tab, so "this case" never resolved; checking `currentObjectApiName` and
  `currentRecordId != ""` worked (5 Nov 2026).
- Resolve any record to the object the agent works with. A user on a Contact, Opportunity or Case page
  who says "this customer" means the parent Account.
- Write record links as relative paths (`<a href="/RECORD_ID">Name</a>`), and never write a link
  without a real record id.

## Why

- Users open the panel from all kinds of pages. Matching only `currentObjectApiName == "Account"`
  made "prep me for this account" fail on a Contact or Opportunity page.
- When the model was left to pick between the page record and a name search, it searched by a
  paraphrased name and briefed the wrong account.
- "What account am I on?" needs a one-line answer from the page, not a full briefing.

## How

```yaml
variables:
    currentRecordId: mutable string = ""
        description: "Id of the record on the page the user has open"
        visibility: "External"
    currentObjectApiName: mutable string = ""
        description: "API name of the object on the page"
        visibility: "External"
    currentPageType: mutable string = ""
        description: "Page type (record, list, home)"
        visibility: "External"
    account_id: mutable string = ""
    account_name: mutable string = ""

subagent account_prep:
    reasoning:
        instructions: ->
            if @variables.account_id == "" and @variables.currentRecordId != "":
                run @actions.find_account
                    with accountName = "this account"
                    with currentRecordId = @variables.currentRecordId
                    set @variables.account_id = @outputs.accountId
                    set @variables.account_name = @outputs.accountName
            if @variables.account_id != "":
                | If the user only asks which record is open, answer in one line: <a href="/{!@variables.account_id}">{!@variables.account_name}</a>, and offer a briefing.
            if @variables.account_id == "":
                | If the user asks which record is open, say you can't see an account on this page and ask which one they mean. Never write a link without a real record Id.
```

Resolve to the parent in Apex, for any object that has an `AccountId` field:

```apex
public static Id accountIdFor(String recordId) {
    Id rid;
    try { rid = Id.valueOf(recordId.trim()); } catch (Exception e) { return null; }
    Schema.SObjectType t = rid.getSObjectType();
    if (t == Account.SObjectType) return rid;
    if (!t.getDescribe().fields.getMap().containsKey('accountid')) return null;
    List<SObject> rows = Database.query('SELECT AccountId FROM ' + t.getDescribe().getName() + ' WHERE Id = :rid LIMIT 1');
    return rows.isEmpty() ? null : (Id) rows[0].get('AccountId');
}
```

Mention the page in `system.instructions` too, so every subagent can use it:

```
Page the user has open: type {!@variables.currentPageType}, object {!@variables.currentObjectApiName}, record {!@variables.currentRecordId}.
```

## Conflicting guidance: URL redaction

Agentforce replaces URLs that are not on the org's Trusted URLs with `URL_Redacted`.

- A Data 360 agent (Aug 2026) found that adding the org's own domains as trusted sites did not stop
  redaction of record links, and that `#DisableURLRedaction#` in the **agent** description (not the
  subagent) did.
- A public service agent (Aug 2026) kept redaction on and allowed only the exact external domains it
  needed under Setup → Trusted URLs, which worked.
- The employee agent above (Oct 2026) used relative record links, which open in the panel without any
  of this.

Recommendation: use relative record links for records in the same org. For external links, add the
exact domains to Trusted URLs first. Use `#DisableURLRedaction#` only when that fails, and remember it
un-redacts every URL the agent emits, including URLs inside query results. Ask the model to put a raw
URL on its own line while testing, so redaction shows up as `URL_Redacted` instead of a label with no
link.

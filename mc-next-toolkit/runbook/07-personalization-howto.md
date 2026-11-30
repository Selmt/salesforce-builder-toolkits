# 07 – Personalisation: best practices and how-tos

Based on end-to-end tests in customer sandboxes (Oct 2026, release 264). Short version first, details below. Worked examples: `examples/b2b-account-contact-personalisation.md`.

## Quick rules

1. **Pick the data source by how the email is sent.** Per person → Data Graph. Per account → activation data.
2. **Use the exact key the email registers.** `$dataGraph`, `My_Lookup_DG`, `Activation`. A wrong key gives empty values, not an error.
3. **Related fields are lists.** Always take the first item.
4. **Encode special characters in activation field names.** A space becomes `_32`, an underscore becomes `_95`.
5. **Encode values in links.** Use `encodeURIComponent`.
6. **Don't test with preview.** Preview can't show activation data or link tokens. Test with a guarded Flow send.
7. **Never trust visible form fields on submit.** Pass an Id, look up the record when saving.

---

## 1. Which data source to use

| How the email is sent | Use | Works in the UI? |
|---|---|---|
| Activation on **Unified Individual / Individual** | **Data Graph** (Flow start Data Graph, or a lookup Data Graph source) | Yes, through the merge-field picker |
| Activation on **Account Contact, Unified Account, custom table** | **Activation data** (fields of the activation row) | No, needs the API to add the source |
| Simple fields passed by the Flow | **Content variables** (Flow → Personalize Message) | Yes, but direct fields only |

- The Data Graph only fills when the activated record is the graph's root. In practice that means person sends only.
- Content variables accept **direct** activation fields only (e.g. `EmailAddress`). Related fields, which are lists, fail with "isn't available to the flow".

## 2. Activation data in emails

**Set-up (API only).** Add this data source to the email. `activationApiName` is the 18-character activation Id:

```json
{"definition": "sfdc_cms__activationDataDataProvider",
 "sfdcExpressionKey": "Activation",
 "attributes": {"activationApiName": "<18-character activation Id>"}}
```

**Syntax**

| Field type | Example |
|---|---|
| Direct field | `{{get (get @root "Activation") "EmailAddress"}}` |
| Direct field with a space in its name ("Account Name") | `{{get (get @root "Activation") "Account_32Name"}}` |
| Direct field with an underscore ("Hashed_AccountId") | `{{get (get @root "Activation") "Hashed_95AccountId"}}` |
| Related field (list) | `{{lookup (lookup (get (get @root "Activation") "Individual") 0) "FirstName"}}` |

**Rules**
- Check the real field names in the activation's audience table (`Activation_Record__c`). Related fields sit in a list named after the object, e.g. `"Individual":[{...}]`.
- Give each related object a filter with a limit of 1 on the activation. Otherwise the list can have many items.
- Use one expression per value. Publishing only checks syntax; an email with many experimental expressions passed publish but failed at send time.
- The data source is tied to one activation in one org. Each org needs its own email version.
- Editing the email in Builder afterwards is safe: the data source and expressions survive a UI save (tested Oct 2026).

## 3. Data Graph in emails

**Two kinds of source**
- **Start Data Graph** (chosen on the Flow): key `$dataGraph`.
- **Lookup Data Graph** (chosen in the email): key is the name you give it, e.g. `My_Lookup_DG`. It looks up by a content variable, e.g. `{{$content.unifiedIndId}}`, which the Flow must fill.

**Syntax**

| What | Example |
|---|---|
| Root field | `{{get (get @root "My_Lookup_DG") "HashedContactId__c"}}` |
| Field in a related list (first item) | `{{get (lookup (get (get @root "My_Lookup_DG") "My_Account_Insight__cio") 0) "Hashed_AccountId__c"}}` |
| Builder merge field (recommended) | `{!$Expression.Hashed_AccountId}`, inserted from the merge-field picker; it handles the list, sort order and first item |

**Rules**
- Prefer Builder merge fields. Hand-written handlebars are only needed inside links or loops.
- A person graph lists **all** accounts of the person. "First item" picks one; it may not be the account the email is about.
- Lookup sources need their key variable. Map it in the Flow, e.g. `unifiedIndId` → the record's Unified Individual Id.
- **Decisions on related objects** ("count of related rows where …") need a Data Graph on the Flow and read from it. On an
  account-based activation with a person graph, the graph is empty and the Decision **fails** (it doesn't take the default
  branch). Decide on direct fields there.

## 4. Links with personal values

**Syntax**
```html
<a href="https://…/landing-page/…?fn={{encodeURIComponent (lookup (lookup (get (get @root "Activation") "Individual") 0) "FirstName")}}&ac={{get (get @root "Activation") "AccountContactId"}}">…</a>
```

**If Builder rejects the link** (it often refuses `https://` followed by merge values), build it with `concat`:
```handlebars
{{concat 'https://' 'www.example.com?acc=' this.Hashed_AccountId__c '&cnt=' (get (get @root "My_Lookup_DG") 'HashedContactId__c')}}
```

**Rules**
- Wrap names, emails and account names in `encodeURIComponent`. Without it, `&`, `#`, `+` and accents (Müller, café) break the link. Ids and hex hashes don't need it.
- Block helpers (`{{#each}}`, `{{#if}}`) are not allowed **inside** `href`. Put them around the whole `<a>` tag.
- Inside `{{#each}}`, use `this.Field` and `{{#if @first}}` to output only one link.
- `urlEncode` is not a supported helper. Plain text that looks like JavaScript (e.g. "(encodeURIComponent)") makes the save fail as "unsafe content".
- Prefer hashed or opaque Ids over names and emails in links. The full URL is stored in Data 360 and in browser history.

## 5. Landing pages and forms

**Landing page recognises the person** only when the email was sent from an Individual or Unified Individual activation. The link token then carries the person's Id, and the page's Data Graph fills. For account-based sends it stays blank.

**Pre-fill a form from the link (UI)**
1. In Form Builder, select the field → Field Default Value → **URL Parameter** → enter the parameter name, e.g. `fn`.
2. Use hidden fields for Ids, e.g. `ac` for the Account Contact Id.
3. In the email link, pass the values as in section 4.

**Opaque link (recommended for personal data)**
- Pass only an Id, e.g. `?ac=07k…`. The form shows no personal data.
- On submit, a trigger looks up the account and contact from the Id and saves them.

**Saving answers**
- Form submissions are not stored by default. The form Flow must create a record, e.g. a custom submissions object.
- Form Flows can only **create** records reliably. Get Records, Update Records, subflows and Apex actions save without error but don't run. Use a before-insert trigger on the created record for lookups.
- System mode is not allowed in form Flows.
- The phone country code is required; Sign Up does nothing until it is set.

**Form text with Data Graph values** (greyed-out paragraphs): only through the API. Form Builder can't insert merge fields into form text.

## 6. Testing

- **Preview and test send can't show** activation data, lookup Data Graphs without a key, or link tokens. Use them for layout only.
- **Test with a guarded Flow send.**
  - Use a test segment with your own test records.
  - Add a decision that only sends for your records.
  - Switch the Flow off right after the send.
- Check results in Data 360:
  - Email Engagement (sends, opens, clicks, the clicked URL);
  - the activation's audience table (the data each row carried);
  - Flow Run (errors).

  Logs can lag about an hour.
- For lookup Data Graphs in preview, enter a key value that really has data. Test persons without data always preview blank.

## 7. Engagement data: what it's recorded against

| Sent from an activation on | Opens and clicks recorded against |
|---|---|
| Individual | the Contact Id |
| Unified Individual | the Contact Id (not the Unified Individual) |
| Account Contact | the Account Contact Id |
| Unified Account | the Unified Account Id |
| Custom table | the table's key |

Decide the send object with reporting in mind. There is no common subscriber key.

## 8. Common errors

| Symptom | Cause | Fix |
|---|---|---|
| All values empty, no error | Wrong data source key (e.g. `$dataGraph` instead of `My_Lookup_DG`), or no activation data source | Use the registered key; add the source |
| Button or block missing | `{{#each}}` over an empty or wrong list | Fix the key; check the list name |
| Some activation fields empty | Field name has a space or underscore | Use `_32` / `_95` encoding |
| "`$ActivationData.Individual.FirstName` isn't available to the flow" | Related (list) field mapped to a content variable | Read it in the email with `lookup … 0` instead |
| "The email contains invalid Handlebars script" | Block helper inside `href`, or bare field inside `#each` | Move the block helper outside the link; use `this.Field` |
| "Remove the unsupported handlebars helper X" | Helper not supported (e.g. `urlEncode`) | Use `encodeURIComponent` |
| "Something isn't right with your URL" | Builder link check on `https://` + merge value | Build the link with `concat` |
| "unsafe content" on save | Text that looks like JavaScript | Reword the text |
| Send fails with `EMAIL_EXTERNAL_TRANSPORT_UNKNOWN_ERROR`, retries for hours | An expression that publishes but fails at render | One expression per value; remove experiments |
| Flow won't activate after email change | Flow still maps content variables the email no longer has | Remove the old mappings |
| Preview shows empty values | Preview has no activation row or lookup key | Test with a guarded Flow send |
| Flow run fails at a Decision: "Cannot convert related object list because the value is not a list. Type: Null" | Decision on a related object (aggregation condition) reads the Flow's Data Graph, which is empty because the activation isn't on the graph's root | Use a person activation with the person graph, or decide on direct fields |

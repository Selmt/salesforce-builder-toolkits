# 21. Prompt Builder Apex resources: template-built inputs and Grid test columns

Found: Nov 2026 (twelve case-level Flex templates moved from code-built to template-built inputs,
two sandboxes, API 66.0). Confirmed by side-by-side runs of old and new inputs and a Grid workbook.

## Rule

- An Apex template resource is `{!$Apex:<Class>.Prompt}`, declared in `templateDataProviders`. The
  class has one `@InvocableMethod(CapabilityType='PromptTemplateType://einstein_gpt__flex')` taking a
  `Request` with **one SObject field** (named like the template input, e.g. `caseRecord`) plus
  optional parameters, and returns `Response { String Prompt }`.
- **A template can use each Apex class only once.** Two resources from the same class with different
  parameters don't save. Make a small class per section (context, safety, similar cases, ...), with
  shared helpers in one of them.
- Parameters can be literal values in the template, e.g. `lens = "Troubleshooting"`. One class can
  then serve several templates.
- **Hybrid inputs: the code sends only what it alone knows.** Give each resource an optional text
  parameter: if the caller fills it, the class returns it unchanged; if it is blank, the class builds
  it from the record. Callers send what they searched or what the user chose (retrieval results, a
  picked option); the template builds the rest (record context, fact sheets). This keeps one template
  usable from Prompt Builder preview, Grid, the AI Summary component and Apex, with the same text.
  For blind evaluations, add a switch in the runner that still sends every input.
- **Old template versions block class deletes and renames.** Deleting a class referenced by any
  version (active or not) fails. Deploy the template with only the versions you keep (the deploy
  removes the others), then delete the class.
- Make retrieval order deterministic (`ORDER BY` with an Id tie-breaker). Otherwise similar-record
  lists change between runs and comparisons of old vs new inputs look like regressions.
- When a template still uses a deprecated model, activation of the new version fails. Move it to a
  current model (Claude Haiku 4.5 for short structured outputs) in the same version.
- Check the org's own naming for prompt classes before proposing names (query `ApexClass` by prefix);
  use the customer's functional prefix, not the project's codename.

## Why

- The code-built approach duplicated the record context in Apex callers and the template, and the
  preview in Prompt Builder showed empty inputs, so nobody could test a template without code.
- The template-built version measured within a second of the old one per call; sending searched
  results from the caller avoided a second search inside the template.

## How

```apex
public with sharing class CaseContextPrompt {
    public class Request {
        @InvocableVariable(required=true) public Case caseRecord;
        @InvocableVariable public String contextText;
    }
    public class Response {
        @InvocableVariable public String Prompt;
    }
    @InvocableMethod(CapabilityType='PromptTemplateType://einstein_gpt__flex')
    public static List<Response> build(List<Request> requests) {
        List<Response> out = new List<Response>();
        for (Request r : requests) {
            Response res = new Response();
            res.Prompt = String.isNotBlank(r.contextText) ? r.contextText : buildFrom(r.caseRecord.Id);
            out.add(res);
        }
        return out;
    }
}
```

### Grid prompt template column

A `PromptTemplate` column created over the Grid REST API (`/services/data/v66.0/public/grid/
worksheets/<id>/columns`) needs, per template input, both `referenceAttributes` and an
`inputTemplate`. Without `inputTemplate` the call fails with HTTP 400 or 403 and no useful message.

```json
"promptTemplateInputConfigs": [{
  "referenceName": "Input:Case",
  "definition": "SOBJECT://Case",
  "referenceAttribute": {"columnId": "<objectColumnId>", "columnName": "Cases", "columnType": "Object"},
  "referenceAttributes": [{"columnId": "<objectColumnId>", "columnName": "Cases", "columnType": "Object"}],
  "inputTemplate": "{{ ref('Cases', '$') }}"
}]
```

`Cases` is the name of the Object column holding the records; `'$'` passes the whole record.

## Conflicting guidance

None found yet.

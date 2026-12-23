# 22. Inline citations for Flex Prompt Templates in Agent Script

**Found:** Dec 2026 (API 66.0–68.0, employee Agent Script agent grounded on unstructured Data 360 files, chunks and structured records).

## Rule

To get **native clickable inline citations** (`citedReferences` with `[1]` markers and links) in Agent Script when using a **custom Flex Prompt Template**, call the template from a thin Apex `@InvocableMethod` wrapper that sets `citationMode = 'post_generation'` and returns **`AiCopilot.GenAiCitationInput`** (`@apexClassType/AiCopilot__GenAiCitationInput`).

## Why

- Calling a custom Flex Prompt Template directly from Agent Script (`target: "prompt://<TemplateName>"` or `generatePromptResponse://<TemplateName>`) returns plain `promptResponse` or `AiCopilot__GenAiCitationOutput`. The Agent Script reasoner only invokes AI Gateway inline citation matching when an action returns **`AiCopilot__GenAiCitationInput`**, so `citedReferences` stays `[]` and sources appear only as plain text (or not at all).
- Calling `POST /einstein/prompt-templates/<Name>/generations` or `ConnectApi.EinsteinLLM.generateMessagesForPromptTemplate` without `citationMode = 'post_generation'` skips the citation service even when `<isCitationEnabled>true</isCitationEnabled>` is active on the template.
- For unstructured DMOs not backed by S3, GCS or Salesforce Drive, Data 360 returns the literal string `"PRE_SIGNING_NOT_SUPPORTED"` as `metadata.link`. The Apex wrapper can replace it with the real URL and title from related metadata fields (e.g. `DocumentUrl__c` and `DocumentName__c`) that the retriever already returns in `sourceRef.contents`.

## How

### 1. Enable citations on a new published template version

Add a new `<templateVersions>` block with `<isCitationEnabled>true</isCitationEnabled>` and update `<activeVersionIdentifier>` (see [04. Prompt template activation](04-prompt-template-activation.md) — editing a published version in place is silently ignored).

### 2. Apex wrapper returning `AiCopilot.GenAiCitationInput`

Make `templateName` and optional prompt inputs (`callerType`) optional so one Apex class can serve multiple templates:

```apex
public with sharing class KnowledgeAnswerAction {
    private static final String DEFAULT_TEMPLATE = 'Knowledge_Answer_Template';
    private static final String PRE_SIGNING_NOT_SUPPORTED = 'PRE_SIGNING_NOT_SUPPORTED';

    @TestVisible
    private static ConnectApi.EinsteinPromptTemplateGenerationsRepresentation mockOutput;

    public class Request {
        @InvocableVariable(required=true label='Question')
        public String question;

        @InvocableVariable(required=false label='Caller Type')
        public String callerType;

        @InvocableVariable(required=false label='Template Name')
        public String templateName;
    }

    public class Response {
        @InvocableVariable(required=true label='Answer')
        public String answer;

        @InvocableVariable(required=true label='Sources')
        public AiCopilot.GenAiCitationInput sources;
    }

    @InvocableMethod(label='Get Knowledge Answer with Citations')
    public static List<Response> getAnswer(List<Request> requests) {
        List<Response> out = new List<Response>();
        for (Request req : requests) {
            ConnectApi.WrappedValue qVal = new ConnectApi.WrappedValue();
            qVal.value = req.question;
            Map<String, ConnectApi.WrappedValue> params = new Map<String, ConnectApi.WrappedValue>{
                'Input:Question' => qVal
            };
            if (String.isNotBlank(req.callerType)) {
                ConnectApi.WrappedValue cVal = new ConnectApi.WrappedValue();
                cVal.value = req.callerType;
                params.put('Input:Caller_Type', cVal);
            }

            ConnectApi.EinsteinPromptTemplateGenerationsInput inp =
                new ConnectApi.EinsteinPromptTemplateGenerationsInput();
            inp.additionalConfig = new ConnectApi.EinsteinLlmAdditionalConfigInput();
            inp.additionalConfig.applicationName = 'PromptBuilderPreview';
            inp.isPreview = false;
            inp.citationMode = 'post_generation';
            inp.inputParams = params;

            String devName = String.isNotBlank(req.templateName) ? req.templateName : DEFAULT_TEMPLATE;
            ConnectApi.EinsteinPromptTemplateGenerationsRepresentation gen = mockOutput != null
                ? mockOutput
                : ConnectApi.EinsteinLLM.generateMessagesForPromptTemplate(devName, inp);

            Response r = new Response();
            r.answer = (gen != null && gen.generations != null && !gen.generations.isEmpty())
                ? gen.generations[0].text.trim()
                : 'NO_ANSWER';
            r.sources = transformCitations(gen != null ? gen.citations : null);
            out.add(r);
        }
        return out;
    }

    @TestVisible
    private static AiCopilot.GenAiCitationInput transformCitations(
        ConnectApi.EinsteinLlmGenerationCitationOutput citations
    ) {
        List<AiCopilot.GenAiSourceReference> refs = new List<AiCopilot.GenAiSourceReference>();
        if (citations != null && citations.sourceReferences != null) {
            for (ConnectApi.EinsteinLlmGenAiSourceReference src : citations.sourceReferences) {
                List<AiCopilot.GenAiSourceContentInfo> contents = new List<AiCopilot.GenAiSourceContentInfo>();
                String docName;
                String docUrl;
                for (ConnectApi.EinsteinLlmGenerationGenAiSourceContentInfo ci : src.contents) {
                    contents.add(new AiCopilot.GenAiSourceContentInfo(ci.fieldName, ci.objectName, ci.content));
                    if (ci.fieldName == 'DocumentName__c' && String.isNotBlank(ci.content)) {
                        docName = ci.content.trim();
                    } else if (ci.fieldName == 'DocumentUrl__c' && String.isNotBlank(ci.content)) {
                        docUrl = ci.content.trim();
                    }
                }
                List<AiCopilot.GenAiSourceReferenceInfo> meta = new List<AiCopilot.GenAiSourceReferenceInfo>();
                for (ConnectApi.EinsteinLlmGenerationGenAiSourceReferenceInfo mi : src.metadata) {
                    String link = String.isNotBlank(docUrl)
                        ? docUrl
                        : (mi.link != PRE_SIGNING_NOT_SUPPORTED ? mi.link : null);
                    String label = String.isNotBlank(docName) ? docName : mi.sourceObjectRecordId;
                    // 4-arg constructor sets the displayed citation label (verified API 66.0+)
                    meta.add(new AiCopilot.GenAiSourceReferenceInfo(
                        link, mi.sourceObjectRecordId, mi.sourceObjectApiName, label
                    ));
                }
                refs.add(new AiCopilot.GenAiSourceReference(null, contents, meta));
            }
        }
        return new AiCopilot.GenAiCitationInput(null, refs);
    }
}
```

### 3. Wire in Agent Script

```yaml
config:
    developer_name: "Support_Knowledge_Agent"
    runtime:
        citation: True

# Inside the subagent actions block:
actions:
    get_knowledge_answer:
        target: "apex://KnowledgeAnswerAction"
        inputs:
            question: string
                is_required: True
                complex_data_type_name: "lightning__textType"
            callerType: string
                is_required: False
                complex_data_type_name: "lightning__textType"
            templateName: string
                is_required: False
                complex_data_type_name: "lightning__textType"
        outputs:
            answer: string
                is_displayable: False
                is_used_by_planner: True
                complex_data_type_name: "lightning__textType"
            sources: object
                is_displayable: False
                filter_from_agent: False
                is_used_by_planner: True
                complex_data_type_name: "@apexClassType/AiCopilot__GenAiCitationInput"
```

### 4. Permissions, testing and caveats

- **Class access:** grant `ApexClass` access on the agent's permission set (`SetupEntityAccess`) so non-admin reps can execute the wrapper.
- **Unit tests:** `AiCopilot.GenAiCitationInput` and `AiCopilot.GenAiSourceReferenceInfo` fields are not readable directly in Apex tests; assert on `JSON.serialize(result)` and use a `@TestVisible mockOutput` hook to reach >75% coverage.
- **Null links are skipped:** if a source's resolved `link` is `null` (for example structured rows with no URL column), the reasoner omits a citation chip for that source even when `label` is populated.
- **Verify in preview:** run `sf agent preview send --authoring-bundle <Agent> --use-live-actions --json` and check that `result.messages[0].citedReferences` contains entries with `type: "link"`, `value`, `label` and `inlineMetadata`.

### 5. Cite only what was used, and open the passage (own run, 2026-12-23)

- **`sourceReferences` is everything retrieved; `citedReferences` is what the answer used** (13 against 3 in one test).
  Passing on all `sourceReferences` lists unused documents and can put the wrong link next to an answer. Keep the sources
  whose `sourceObjectApiName` + `sourceObjectRecordId` appear in `citedReferences`; if a cited link has
  `c__chunkRecordIds`, match the link too. Fall back to all sources when nothing is cited. Run claim or wording checks
  on the full list.
- **Links must be absolute `https://`.** Relative `/lightning/...` links are dropped from native citations. Replace
  `&amp;` with `&` in viewer links.
- **Passage links from a Custom SQL retriever:** select the chunk's `RecordId__c` (for example `AS "ChunkRecordId"`) and
  set `chunkObjectApiName` (chunk DMO) and `chunkRecordIdColumnName` in `queryCitationDefinition`. Viewer links then
  carry `c__chunkObjectApiName` and `c__chunkRecordIds`. Without them the link opens the document only.
- **Retest after a minute.** A question asked seconds after activating the new retriever version still returned links
  without the passage; the same question shortly after had them.

### 6. Checking verbatim quotes: footnote asterisks (own run, 2026-12-23)

If Apex checks that a quoted claim matches the stored wording, normalise both sides the same way. Removing Markdown `**` only
from the answer rejects every claim whose own footnote mark is `**`, and the user sees "no answer" for a correct quote.
Accept the quote if it matches either as written or with `**` removed on both sides, and add a test with a `**` footnote.
A vector-only retriever also does not find a claim by its ID; use hybrid search if people ask by ID.

### 7. One kind of citation, and why a marker lands inside a word (own run, 2026-12-23)

- **Choose platform citations or instruction-based citations, not both.** [Salesforce Help](https://help.salesforce.com/s/articleView?id=ai.generative_ai_trust_citations.htm&type=5)
  presents them as two ways. A typed "Sources" list from Apex or the prompt, plus `GenAiCitationInput`, gives two lists. Return
  the plain answer and tell the agent to name the document in a sentence, without links, URLs or a source list.
- **Don't pass raw file addresses in `contents`.** The agent copied a storage URL from a `DocumentUrl__c` field into its answer,
  in place of the viewer link the action had returned. Leave such fields out when a viewer link exists.
- **`inlineMetadata.location` is set before the message is post-processed.** Every `&gt;` or `&amp;` in front of the marker puts
  it 3 or 4 characters early; stripped bold, list numbers or line-end spaces put it too late. Tell the agent to write
  plain text and to avoid `>` and `&` outside quoted wording. Result: 11 of 12 markers exact; the other followed an `&`.
- **`sf agent preview` strips list numbers, Grid does not.** Judge marker positions in Grid or on the real page.
- **The Service Assistant Case panel can be far off** although Grid is exact: 283, 283 and 593 characters late in three stored
  answers, once past the end of the text. Compare `location` with the end of `claim` in `RecActorActionFeed.Content`. Cause not known.
- **State the source type by rule, not by judgement.** The agent called PDF user guides "internal knowledge" although the action had
  labelled them correctly. Telling it that any PDF or text file is a product document fixed it.
- **A source is sometimes missing** for a question that normally has one (1 of 7 runs). Repeat the question before looking
  for a setup error.

## Conflicting guidance

- **2026-12-23:** the example in step 2 passes every content field and prefers `DocumentUrl__c` as the link. That suits public web
  pages. For files with a Salesforce viewer link, follow sections 5 and 7 instead.

| Approach | Use when | Limitation |
|---|---|---|
| **Apex wrapper returning `AiCopilot.GenAiCitationInput`** (recommended for custom prompts) | You need a custom Flex Prompt Template (tone, caller gating, verbatim safety/claims rules) **and** clickable native inline `[1]` citations in Agent Script. | Adds one small Apex class + test class; sources without a URL won't render a chip. |
| **Standard Knowledge action (`Answer Questions with Knowledge` + `knowledge:` block)** | Default Knowledge prompt is acceptable and you use an Agentforce Data Library or Knowledge Articles. | Cannot enforce custom rep-facing prompt rules; file links rely on presigned URLs or harmonized viewer. |
| **Direct `prompt://` action in Agent Script** | Plain-text `Source:` line (or Markdown links printed by the template) is sufficient. | Native `citedReferences` stays empty in Agent Script. |

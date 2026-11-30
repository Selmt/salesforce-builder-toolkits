# 02 — Data Graph and personalisation

## Where merge data can come from

| Source | Works in | Notes |
|---|---|---|
| Activation attributes (Triggering Activation Data) | activation-triggered Flow, email | Reliable. Reference by **preferred name**. Email needs the activation data provider (below). |
| Start-element Data Graph (`<dataGraph>` on the Flow start) | Flow, email | Hydrates only when the activated key equals the graph root (gap D1); allow time (D2). |
| Landing-page Data Graph (`sfdc_cms__dataGraphDataProvider`) | landing page, form | Resolved from the click token id (gap I1). |
| `cdpGetDataGraph` (root id) / `cdpGetDataGraphByLookup` (lookup key) | Flow | Returns JSON text (`output_json__c` / `data`); not usable as email merge data (D3). |

## Choosing the graph root
- Root = the id the consumer receives: activated key for Flows; click-token id for landing pages.
- Person sends (Individual / Unified Individual activation) → person graph rooted on Unified Individual; the page
  resolves it from the source Individual in the token.
- Account × person sends → graph rooted on the custom DMO (accepted as root; lookup by URL-encoded composite key:
  `GET ssot/data-graphs/data/<graph>/<key>`).
- Budget 5 hops from the root (gap D6).

Create graphs with `POST ssot/data-graphs` (see `templates/graph_on_custom_dmo.json`); poll status until `ready`
(`GET ssot/data-graphs/metadata`, rows keyed on `developerName`). The first full run fills values a few minutes later;
lookups return `404 No Matching DataGraphs found` until then.

## CMS expression syntax

Declare each value once in `contentBody["lightning:expressions"]`:

```json
{"definition":"sfdc_cms__multiLevelExpression","label":"First_Name","sfdcExpressionKey":"First_Name","default":"",
 "attributes":{"expressionGroups":[{"name":"group0","resource":"{!$dataGraph.ssot__FirstName__c}"}]}}
```

Related object: one group per hop, each referencing the previous group, `selectionIndex` on the last
(optional `expressionSort` / `expressionRule` per group, as the Builder writes them):

```json
{"definition":"sfdc_cms__multiLevelExpression","label":"Business_Name","sfdcExpressionKey":"Business_Name","default":"",
 "attributes":{"expressionGroups":[
   {"name":"group0","resource":"{!$dataGraph.UnifiedLinkssotIndividual{INDIVIDUAL_RULESET}__dlm}"},
   {"name":"group1","resource":"{!group0.ssot__Individual__dlm}"},
   {"name":"group2","resource":"{!group1.ssot__AccountContact__dlm}"},
   {"name":"group3","resource":"{!group2.ssot__Account__dlm}"},
   {"name":"group4","resource":"{!group3.ssot__Name__c}","selectionIndex":0}]}}
```

Use:
- heading / paragraph text: `{!$Expression.First_Name}`
- HTML block: `{{fallback (get (get @root "$dataGraph") "ssot__FirstName__c") ""}}`
- bare `{!$dataGraph.<field>}` renders `undefined` when empty; `{{#if}}` / `{{#each}}` are not evaluated on landing pages.

## Activation data in email (undocumented)

```json
"lightning:dataProviders":[{"definition":"sfdc_cms__activationDataDataProvider","sfdcExpressionKey":"Activation",
  "attributes":{"activationApiName":"<18-char activation id>"}}]
```

then `{{get (get @root "Activation") "UnifiedAccountId"}}` (preferred attribute names). Use this to put account context
into a link, e.g. `?ua={{…UnifiedAccountId}}`.

## Personalising a form
Forms have no pre-fill yet (gap F1). Expressions written into form paragraph text by API render; Data Graph values for
lists take the first record. Text the visitor should see about "which account" belongs on the landing page or comes from
a graph rooted on the activated account × person key.

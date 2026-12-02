# 04. Prompt template activation and new versions

Found: Aug 2026 (activation by metadata), Oct 2026 (new version of a template used by an active Flow).
Checked against field reports on 17 Oct 2026. Related-list data provider added 4 Nov 2026.

## Rule

A `GenAiPromptTemplate` is active only when its metadata has **both**:

- `<status>Published</status>` on the version you want, and
- a root-level `<activeVersionIdentifier>` equal to that version's `<versionIdentifier>`.

Deploy it with Metadata API version **66.0 or later**. That is the supported headless way to
activate a template; no separate activate call is needed.

Confirmed: an Agentforce DX reviewer described the same workaround (deploy, retrieve, inject
`activeVersionIdentifier`, redeploy) and said a unified activation API isn't GA yet
(2026-08-18).

## Why

A template can show `Published` on a version and still be inactive when
`activeVersionIdentifier` is missing. `sf agent validate` passes anyway. The symptoms all point
somewhere else:

| Symptom | Real cause |
|---|---|
| `sf agent publish authoring-bundle` fails with `Validation failed for action(s) '<action>'... must specify at least one input / output` on a prompt action | **Two possible causes; check both.** (a) The action's inputs or outputs are not declared, or don't match the template's schema (lesson 01): an engineer told a user hitting this error to fix the I/O declarations (2026-07-03). (b) The target template is inactive, so it exposes no inputs or outputs to the compiler even when the declarations are right. Check the declarations against the template first, then the template's active state (`activeVersionIdentifier`). |
| `MISSING_RECORD: No active template version` from `/actions/custom/generatePromptResponse/<name>` or `ConnectApi.EinsteinLLM.generateMessagesForPromptTemplate` | Template inactive. |
| Flow deploy fails with `The FlexTemplate://… capabilityType specified in the flow metadata is invalid` | The Flow references a template that is not active in the target org yet. |
| Deploy fails with `Property 'activeVersionIdentifier' not valid in version 62.0` | API version too old. Use 66.0+ in `package.xml` or `sourceApiVersion`. |
| Deploy fails with `You cannot deactivate a Generative AI Prompt Template if it is referenced by another resource.` | A template deploy runs deactivate → replace → reactivate internally, and the deactivate step is blocked by the reference; the whole deploy rolls back and the template stays as it was. You deployed new content into the active version of a template that an active Flow or agent uses. Add a new version instead (below). The same error was also reported when switching the active version (2026-08-17); if a new version doesn't get past it, detach the reference (below). |

## How

### Activate an existing template

```bash
sf project retrieve start --metadata "GenAiPromptTemplate:<TemplateName>" --target-metadata-dir /tmp/pt
# unzip, then note the <versionIdentifier> of the version to activate, for example <hash>=_6
```

```xml
<GenAiPromptTemplate xmlns="http://soap.sforce.com/2006/04/metadata">
    <activeVersionIdentifier><hash>=_6</activeVersionIdentifier>
    <developerName><TemplateName></developerName>
    <!-- ... -->
    <templateVersions>
        <!-- ... content, inputs, primaryModel ... -->
        <status>Published</status>
        <versionIdentifier><hash>=_6</versionIdentifier>
    </templateVersions>
    <type>einstein_gpt__flex</type>
</GenAiPromptTemplate>
```

```bash
sf project deploy start --metadata-dir /tmp/pt   # package.xml <version>66.0</version> or later
```

A successful deploy lists the template as `Changed`. Refresh Prompt Builder to confirm it shows
Active, then re-run the agent publish.

To deactivate, set the version to `<status>Draft</status>` and remove `<activeVersionIdentifier>`,
then deploy at 66.0+. Keep the old identifier so you can reactivate later.

### Ship new content for a template an active Flow or agent uses

1. Retrieve the template so the local file has **all** existing versions.
2. Note the identifier format `<base64hash>=_N` and the highest `N`. The new version is
   `<same hash>=_N+1` (skip numbers already used by drafts).
3. Append a new `<templateVersions>` block before `<type>` with the full new `<content>`, every
   `<inputs>` entry, `<isCitationEnabled>`, `<primaryModel>`, `<status>Published</status>` and the new
   `<versionIdentifier>`.
4. Point the root `<activeVersionIdentifier>` at the new identifier.
5. Deploy. Because a new active version is named, the platform can retire the old one without the
   "cannot deactivate" error.

What does not work:

- Deploying a single-version file with changed content (blocked by the reference lock).
- Adding a Draft version without changing `activeVersionIdentifier` (same error).
- Custom identifiers such as `MyTemplate_v2` (rejected; must be `<hash>=_N`).
- Setting `activeVersionIdentifier` while leaving `versionIdentifier` out of the new block (the
  platform can't resolve the reference).
- Changing `<content>`, `<isCitationEnabled>` or `<templateDataProviders>` while reusing an existing
  `<versionIdentifier>`. On a referenced template it can be blocked by the lock; **even when
  `sf project deploy start` succeeds and reports `Changed`, the org silently keeps serving the old
  published version** (re-confirmed Dec 2026, API 66.0–68.0). Always append a new `<templateVersions>`
  block with the next `<versionIdentifier>`, update `<activeVersionIdentifier>`, and verify the live
  prompt with `POST /services/data/v66.0/einstein/prompt-templates/<DevName>/generations` using
  `"isPreview": true`.

If the "cannot deactivate" error persists even with a new named version, the workaround reported by field teams is to detach the reference: remove the template from the Flow or agent that uses it, deploy,
switch the template's active version, then re-attach the reference and deploy again
(2026-08-17). Detach
the reference, not the agent's active state (see the deactivation trap under Conflicting guidance).

### Related-list merge fields need a data provider

Found: 4 Nov 2026 (SimilarCasesLWC, `APM_Case_Flex_Test` in an SDO, modelled on an existing
template that already had the block).

A flex template that uses `{!$RelatedList:<Input>.<List>.Records}` fails deploy and validate with
`MISSING_DATA_PROVIDERS` unless the version declares a provider for it. No Flow or Apex is needed:

```xml
<templateDataProviders>
    <definition>invocable://getRelatedList</definition>
    <description>Gets a related list for the specified parent record id and related list name</description>
    <label>Notes &amp; Attachments</label>
    <parameters>
        <definition>primitive://String</definition>
        <isRequired>true</isRequired>
        <parameterName>parentRecordId</parameterName>
        <valueExpression>{!$Input:Case.Id}</valueExpression>
    </parameters>
    <parameters>
        <definition>primitive://String</definition>
        <isRequired>true</isRequired>
        <parameterName>relatedListName</parameterName>
        <valueExpression>CombinedAttachments</valueExpression>
    </parameters>
    <referenceName>RelatedList:Case.CombinedAttachments.Records</referenceName>
</templateDataProviders>
```

With `CombinedAttachments` the template grounds on the attached files' contents, not only their
metadata (confirmed in a Prompt Builder preview). The block goes inside `<templateVersions>`, before
`<versionIdentifier>`.

### Deploy order when templates and Flows depend on each other

Templates can use Flows as data providers (`flow://…`), and Flows can use templates
(`FlexTemplate://…`). A single deploy is atomic, so one bad component rolls everything back. Split it:

1. Apex and the Flows that don't reference new templates.
2. Prompt templates (their `flow://` providers now exist), deployed active as above.
3. Flows with `FlexTemplate://` capabilities (their templates are now active).
4. The agent.

A Flow retrieved from an org can carry `<status>Draft</status>` when a newer draft sits on top of the
active version. Set `<status>Active</status>` before deploying, or its `flow://` data provider fails
at runtime. A check-only deploy can't validate this chain, because each phase must commit before the
next.

### Diagnose without a browser

```bash
sf api request rest "/services/data/v66.0/einstein/prompt-templates/<TemplateName>?includeContent=true"
printf '{"inputs":[{"Input:<InputName>":"<question>"}]}' > /tmp/body.json
sf api request rest "/services/data/v66.0/actions/custom/generatePromptResponse/<TemplateName>" -X POST -b @/tmp/body.json
```

In the read response, check `fields.IsActive`, `fields.LastUsedVersionNumber`, and
`childRelationships.GenAiPromptTemplateVersions[].fields.VersionNumber` / `.Content` to see whether the
new content landed. The read endpoint sometimes lags and lists only the old version; trust
`LastUsedVersionNumber` on the parent. Testing the invocable directly separates template problems from
agent problems.

- `sf api request rest -b` needs the `@` prefix for a file, and the method flag is `-X POST`
  (not `--method`).
- Let `sf api request rest` handle auth. A hand-built `Authorization: Bearer <token>` header often
  returns `INVALID_AUTH_HEADER`.

### Verified dead ends

None of these activate a template. Don't retry them; they return `NOT_FOUND`, `METHOD_NOT_ALLOWED`,
`INVALID_TYPE` or "no such method":

- `POST` / `PUT` / `PATCH` on `/services/data/vXX.0/connect/ai/prompt-templates/...` and
  `.../connect/einstein/llm/prompt-templates/...`.
- `/services/data/vXX.0/einstein/prompt-templates/{id|name}` and the guessed sub-paths `/status`,
  `/publish`, `/activate`, `/versions/{id}/activate`, `/active-version`. The resource is GET/HEAD only.
- Tooling or data API: `GenAiPromptTemplate` and `GenAiPromptTemplateVersion` are not sObjects
  (`INVALID_TYPE`). The `Prompt` / `PromptVersion` sObjects are the legacy in-app guidance objects,
  unrelated to Prompt Builder.
- `ConnectApi.EinsteinLLM` has no activate, publish or status method. Its only template method,
  `generateMessagesForPromptTemplate`, also throws `No active template version` on an inactive
  template, even with `isPreview=true`.
- `<active>true</active>` in the metadata XML fails with `Element active invalid at this location`.
- Deploying `<status>Draft</status>` and then `<status>Published</status>` without
  `activeVersionIdentifier` doesn't activate anything.

## Conflicting guidance

**Can a template be activated headlessly?**

- Older guidance (Aug 2026, early) said activation is UI-only: no Metadata field, CLI, Connect REST,
  Tooling or `ConnectApi` route sets the template active, so you must click Activate in Prompt
  Builder. It also advised stripping `<versionIdentifier>` to force a new version.
- Newer, live-tested guidance (mid-Aug 2026, re-confirmed Oct 2026 on a template used by an active
  Flow, and in a four-phase deploy of an agent with four templates) shows the root
  `<activeVersionIdentifier>` activates the template, provided the deploy uses API 66.0+.

**Recommendation: use the metadata route.** The older finding most likely came from deploying without
`activeVersionIdentifier`, or at an API version that rejects it. What still holds from the older
guidance:

- The REST, Tooling and `ConnectApi` endpoints really don't activate anything. The
  `/einstein/prompt-templates/...` resource is read-only, `GenAiPromptTemplate` is not a Tooling or
  data sObject, and `<active>true</active>` is not a valid element.
- **Deactivating the agent to unlock a referenced template is a trap.** The deploy's reactivate step
  then doesn't reliably fire and the template is left Published but inactive. Add a new version with
  `activeVersionIdentifier` instead.
- Don't strip `<versionIdentifier>` from a block you want to activate. To create a new version, give
  it the next `<hash>=_N` identifier explicitly, as above.
- Prompt Builder (edit, save, Activate, then retrieve into source) remains a valid fallback when you
  can't deploy at 66.0+.

**What does "must specify at least one input / output" on a prompt action mean?**

- Superseded (until Oct 2026): the error always means
  the template is inactive, and the action's I/O declaration is not the problem.
- Newer (2026-07-03): an
  engineer diagnosed the same error as undeclared action inputs and outputs.

**Recommendation:** treat it as two causes. Check the declarations against the template schema
(lesson 01), then check `activeVersionIdentifier`. An inactive template is still a common cause, but
not the only one.

**Does naming a new active version always avoid "cannot deactivate"?**

- This lesson (Oct 2026, live-tested): adding a new `<hash>=_N+1` version and pointing
  `activeVersionIdentifier` at it lets the platform retire the old version without the error.
- Field reports (2026-08-17):
  switching the active version failed with the same error; the reported fix was to detach the Flow or
  agent reference, deploy, and re-attach.

**Recommendation:** try the new-version procedure first; fall back to detaching the reference if the
error persists. the field report doesn't say whether a new named version was used, so both may hold.

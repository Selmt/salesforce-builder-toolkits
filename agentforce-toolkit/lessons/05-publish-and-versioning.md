# 05. Publishing, versioning, access and deletion

Found: Aug 2026 (fork incident, `--skip-retrieve`, deletion order), Oct 2026 (more than 20 publishes
of one employee agent with `--skip-retrieve`). Checked against field reports on 17 Oct 2026.

## Rule

- An agent's identity is `config.developer_name`. It must be unique per org. Same `developer_name`
  means same agent; a different one means a new agent (a fork).
- Keep the bundle folder named exactly the bare `developer_name` (`Sales_Assistant/`, not
  `Sales_Assistant_3/`). `sf agent publish authoring-bundle --api-name X` finds the bundle by the
  `developer_name` inside the `.agent` file and expects a folder of the same name.
- Never rename `developer_name` to silence the validator's "doesn't match folder name" warning. That
  creates a fork.
- Never invent action `source:` ids. In the org they are a restricted picklist of real
  `GenAiFunctionDefinition` records. Reuse the ids already in the bundle; several subagents may
  reference the same real id.
- A committed (published) version is immutable. To change a live agent, publish a new version on the
  same `developer_name`. There is no partial publish: every publish mints a whole new version.
- The `Sales_Assistant_1`, `Sales_Assistant_2` `AiAuthoringBundle` records in an org are the agent's
  committed v1 and v2 bundles. That `_<version>` suffix belongs to the metadata retrieve/deploy path
  (`package.xml` with `BotVersion` / `AiAuthoringBundle`); `sf agent publish` does not resolve bundles
  by it.
- Publish creates a new version; it does not activate it. Activate explicitly, then grant access.
- Never trust the publish exit code. Verify the version and the compiled planner bundle.

## Recommended workflow: publish with `--skip-retrieve`

A normal publish retrieves the published artefact and writes a `<target>` element into
`bundle-meta.xml`. That element locks the local bundle to one committed version; the next edit then
fails with `content cannot be changed once the bundle version is published` or
`We can't change the field Target after it has already been set`. `--skip-retrieve` publishes without
writing the lock, so the same source folder stays editable for the next iteration.

The publish command searches only the **default package directory** from `sfdx-project.json`, even
though `sf agent validate authoring-bundle` can find a bundle in another listed package directory.
If the bundle intentionally lives elsewhere, make that package directory the default for the
publish, then restore the project config. Do not copy the bundle into two package directories:
duplicate source folders make later publishes and deploys ambiguous (live service-agent clone,
Oct 2026).

Keep `bundle-meta.xml` exactly like this, with **no** `<target>`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<AiAuthoringBundle xmlns="http://soap.sforce.com/2006/04/metadata">
  <bundleType>AGENT</bundleType>
</AiAuthoringBundle>
```

```bash
sf agent validate authoring-bundle --api-name Sales_Assistant --json
sf agent publish authoring-bundle --api-name Sales_Assistant --skip-retrieve --json   # several minutes; run in the background
sf agent activate --api-name Sales_Assistant --version <N> --json
sf data query -q "SELECT VersionNumber, Status FROM BotVersion WHERE BotDefinition.DeveloperName = 'Sales_Assistant' ORDER BY VersionNumber"
```

Check `bundle-meta.xml` after every publish. If a `<target>` line appeared, delete it and re-validate.

- Validation: info-level `unused-variable` findings and the folder-name warning are fine. Lowercase
  `true` / `false` inside JSON string literals in instructions are correct; don't "fix" them, or the
  payload the agent emits breaks.
- A successful publish returns `{"success": true, "botDeveloperName": "Sales_Assistant", ...}`.
- Before activating, confirm no fork appeared: the query below must return only the bare name.

```bash
sf data query -q "SELECT DeveloperName, CreatedDate FROM BotDefinition WHERE DeveloperName LIKE 'Sales_Assistant%' ORDER BY CreatedDate"
```

Confirmed by an Agent Builder engineer: `bundle-meta.xml` should contain only
`<bundleType>AGENT</bundleType>`; remove `<target>` before deploying to another org, then commit
(publish) and activate the version in the target org (2026-09-10).
The same advice was repeated a month later, with one more detail: retrieving the bundle while the
agent's latest version is a Draft gives a `bundle-meta.xml` without `<target>` (2026-10-13).

### Moving an agent between orgs

- Metadata deploy: strip `<target>` as above, deploy the bundle, then publish and activate in the
  target org. A committed version doesn't carry over by deploy; neither does custom Lightning type
  card registration (lesson 09).
- Change Sets: migration worked only when the selected bundle was an uncommitted draft version (one
  not tied to a `BotVersion`) (2026-09-10).

A publish can print `✔ Publish Agent` and then fail on the local write-back with one of the two
errors above. Only the write-back failed; the version landed. Confirm with the `BotVersion` query.

## Alternative workflow: bump `<target>` to the next version

When the local bundle already carries a `<target>` (for example it came from a retrieve) and you
want the version number pinned in source, publish into the next version explicitly:

```xml
<AiAuthoringBundle xmlns="http://soap.sforce.com/2006/04/metadata">
  <bundleType>AGENT</bundleType>
  <target>Sales_Assistant.v<N+1></target>
</AiAuthoringBundle>
```

1. Find the highest version `N` with the `BotVersion` query.
2. Make sure only one folder under `aiAuthoringBundles/` has this `developer_name`. Move any
   retrieved `Sales_Assistant_1/` folder out of the way first.
3. Validate, publish with `--json`, confirm no second `BotDefinition` appeared, then activate `N+1`.

## Publish errors

| Error | Cause | Fix |
|---|---|---|
| `CannotFindBundle: Cannot find an authoring bundle in <project>/<default-package> that matches <Agent>` | The bundle is outside the default package directory; or its folder/name doesn't match `developer_name` and `--api-name`. Validation can still pass when the bundle is in another listed package. | Make its package directory the temporary/default package for publishing, or move the single source folder there. Keep the folder, `developer_name` and `--api-name` equal. Don't change `developer_name`. |
| `content cannot be changed once the bundle version is published` / `We can't change the field Target after it has already been set` | The local bundle points at a committed version (a `<target>` written by a previous publish or retrieve). | Remove `<target>` and publish with `--skip-retrieve`, or bump `<target>` to `v<N+1>`. If it appears after `✔ Publish Agent`, only the write-back failed (above). |
| `bad value for restricted picklist field: <uuid>` | An action `source:` is not a real `GenAiFunctionDefinition` in this org. | Use existing ids only. Check with `SELECT DeveloperName FROM GenAiFunctionDefinition WHERE DeveloperName IN (...)`. |
| A second bot `Sales_Assistant_1` appears after publish | `developer_name` was changed, which created a new agent. | Undo the fork (below), restore the bare name and republish. |

## Verify what actually compiled

```bash
sf org list metadata -m GenAiPlannerBundle          # pick Sales_Assistant_v<N> by lastModifiedDate
sf project retrieve start --metadata "GenAiPlannerBundle:Sales_Assistant_v<N>" --target-metadata-dir ./.tmp-verify
# unzip unpackaged.zip, then grep for each action and pinned id
```

- Retrieves into a metadata dir produce `unpackaged.zip`; unzip before grepping.
- Pass `--api-version 66.0` (or later). With the CLI default, the retrieve of an Agent Script planner bundle succeeds
  but returns only `package.xml` (seen 4 Nov 2026, employee agent).
- `agentGraph/*.json` is base64. Decode it before searching, or every name greps as missing.
- A pinned `ragFeatureConfigId` gains a per-version suffix (`<id>_<uuid>`) when published. That is
  normal.
- Older planner bundle versions can be empty shells. Always check the newest one.
- Actions and connected subagents can be dropped silently while publish reports success.

## Access

Publishing and activating make the agent exist. Users still see nothing until a permission set grants
it:

```xml
<agentAccesses>
    <agentName>Sales_Assistant</agentName>
    <enabled>true</enabled>
</agentAccesses>
```

`AgentAccess` is not queryable with SOQL; check the grant by retrieving the permission set. A
permission set that names a deleted agent can no longer be deployed, so repoint or remove the grant
when you delete an agent. Employee agents also need Apex class access for every class their actions
call, and for every Apex type used in an output (see lesson 09).

## Delete an agent

`BotDefinition` can't be deleted through the data API, and the components reference each other.
The working order:

1. `sf agent deactivate --api-name <Agent>` (no `--version` flag; it acts on the active version).
2. Destructive deploy of the `AiAuthoringBundle`. It cascades and removes the `BotDefinition`, every
   `BotVersion` and every `GenAiPlannerBundle`.

```xml
<!-- destructiveChanges.xml; package.xml is an empty package at the same API version -->
<Package xmlns="http://soap.sforce.com/2006/04/metadata">
    <types><members><Agent></members><name>AiAuthoringBundle</name></types>
    <version>66.0</version>
</Package>
```

Run it with `--dry-run` first. Deleting other components first gives misleading errors, each pointing
one step up the chain:

| Deleted first | Error |
|---|---|
| `Bot` | `setup object in use` |
| `GenAiPlannerBundle` | `This generative ai planner definition is referenced elsewhere…` |
| `BotVersion` | `This bot version is referenced elsewhere… Authoring Bundle Definition Version` |

Bot developer names (and their ML domain names) stay reserved after deletion: a new deploy with the
same name fails with `This Name already exists or has been previously used`.

## Undo an accidental fork

If a rename created a second agent `Sales_Assistant_1`, be careful: the original agent's committed
bundles are also named `Sales_Assistant_<version>`. Identify the fork by `CreatedDate` on
`BotDefinition` (the later-created `Sales_Assistant_1` is the fork), delete the fork's `Bot` first
(destructive post-change; this releases the planner), then its `GenAiPlannerBundle`
(`Sales_Assistant_1_v1`). Do not delete an `AiAuthoringBundle` named `Sales_Assistant_1` unless you
have confirmed it belongs to the fork, because that cascade removes a whole agent.

```xml
<!-- package.xml: an empty package with <version>; destructiveChangesPost.xml: -->
<Package xmlns="http://soap.sforce.com/2006/04/metadata">
    <types><members>Sales_Assistant_1</members><name>Bot</name></types>
    <version>66.0</version>
</Package>
```

```bash
sf project deploy start --manifest .destroy/package.xml \
  --post-destructive-changes .destroy/destructiveChangesPost.xml --json
```

The planner delete may report `setup object in use` for a while after the bot delete; that is an
async release delay. Retry later or remove it in Setup. The orphaned planner isn't wired to any active
agent, so leaving it for a while is harmless.

## Tooling notes

- Publish takes several minutes; `✔ Publish Agent` appears early and the rest is the local
  write-back.
- Always pass `--json` to `sf agent publish`. If you guard publishes with a local shell hook, note
  that a hook matching the word "publish" also fires on echo text in the same command.
- Install `@salesforce/plugin-agent` 2.0.0 or later (needed for scripted preview, lesson 06). If your
  npm config sets a minimum release age, `@latest` can hang polling for a version npm hides; pin an
  older version instead. A check of field reports on 17 Oct 2026 found no plugin-agent 2.x change to publish or
  `<target>` handling.
- `BotDefinition` is queryable with normal SOQL but not with `--use-tooling-api`;
  `GenAiPlannerDefinition` needs `--use-tooling-api`.

## Conflicting guidance

- **`--skip-retrieve` versus bumping `<target>`.** The `<target>` bump came from an early Aug 2026
  fork recovery and works. `--skip-retrieve` was adopted a week later, was used again for a service
  agent later that month, and was used for every publish of an employee agent in Oct 2026 without a
  lock or fork. An Agent Builder engineer's advice to keep only `<bundleType>` in `bundle-meta.xml`
  supports this (2026-09-10).
  **Recommendation: `--skip-retrieve` with no `<target>` for iterative, source-controlled
  work.** Use the `<target>` bump when you inherit a bundle with a `<target>` and need to publish
  without restructuring it. Both share the rules at the top: bare folder name, unchanged
  `developer_name`, real `source` ids.
- **Deleting `AiAuthoringBundle`.** The fork recovery said never delete an `AiAuthoringBundle`; the
  deletion procedure deletes exactly that. Both are right for their goal: deleting the bundle removes
  the whole agent it belongs to, which is what you want when retiring an agent and the opposite of
  what you want when the name is shared with the original agent's committed versions.
